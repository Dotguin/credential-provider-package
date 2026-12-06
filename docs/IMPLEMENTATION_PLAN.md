# 구현 계획 및 위임 지침

이 문서는 단계별 구현 계약과 최초 공개 릴리스 조건을 기록한다. 실행 결과는 [호환성 표](compatibility.md), 현재 릴리스 절차는 [운영 문서](release-runbook.md)에 기록한다. 설계 기준은 [SDD](SDD.md), 수용 조건은 [ACCEPTANCE](ACCEPTANCE.md)다.

## 1. 실행 순서와 책임

| 순서 | 작업 | 선행 조건 | 산출물 | 수용 기준 |
| --- | --- | --- | --- | --- |
| T01 | 입력·소스·도구 고정 | SDD 검토 | lock, 입력 검증기, 소스 resolver | AC01–AC03 |
| T02 | 두 아키텍처 바이너리 빌드 | T01의 빌드 입력 확정 | Go builder, build manifest, upstream unit 결과 | AC04, AC12 및 AC11의 사전 smoke |
| T03 | DEB 패키징 | T02 출력 계약 + T01 package metadata | Dockerfile-deb, DEB metadata, build-deb.sh | AC05–AC09 |
| T04 | RPM 패키징 | T02 출력 계약 + T01 package metadata | Dockerfile-rpm, RPM spec, build-rpm.sh | AC05–AC09 |
| T05 | 패키지 matrix 및 수명주기 검사 | T03, T04 | package tests, 12조합 보고서 | AC07–AC12 |
| T06 | SBOM·빌드 정보·자산 집계 | T03, T04, T05 | 9개 최종 자산, 검사기 | AC13, AC14, AC18 |
| T07 | GitHub Actions 및 provenance | T01–T06 | CI, release workflow, attestation | AC15–AC17 |
| T08 | 운영 문서 및 통합 검증 절차 | T05–T07 | 사용법, 호환성 표, 테스트 증거 | AC19, AC20 |
| T09 | 최초 Release 수행 | T01–T08 gate 완료 | `vX.Y.Z-N` GitHub Release | AC01–AC20의 해당 필수 조건 |
| T10 | 선택: upstream 추적 | T09 이후 | 변경 후보 보고/PR 제안 workflow | 별도 P2 수용 기준 |

T03과 T04는 T02의 manifest와 파일 배치 계약을 공유한 후 병렬 작업할 수 있다. T05의 harness와 T06의 metadata 생성기는 인터페이스를 합의하면 병렬 준비가 가능하지만 최종 검증은 실제 패키지를 대상으로 한다. T07이 별도 빌드 로직을 복제하지 않도록 로컬 스크립트를 먼저 완성한다.

## 2. 목표 파일과 소유 책임

아래 표는 단계별 파일 계약을 정의한다.

| 경로 | 책임 |
| --- | --- |
| `upstream.lock.json` | upstream tag/commit, revision, toolchain, 이미지 및 도구 고정 |
| `build.sh` | 아키텍처별 바이너리 빌드의 사용자 진입점 |
| `build-deb.sh`, `build-rpm.sh` | 검증된 build 디렉터리를 받아 패키지 생성 |
| `Dockerfile-build` | 고정 Go 환경에서 소스 검증·unit test·compile |
| `Dockerfile-deb`, `Dockerfile-rpm` | 각 패키지 metadata와 payload 조립 |
| `packaging/deb/control.in` | Package, Version, Architecture, Depends, Maintainer, Description |
| `packaging/rpm/ecr-credential-provider.spec.in` | Name, Version, Release, arch, Requires, 명시적 파일 목록 |
| `packaging/docs/README.md` | 설치 payload에 포함할 운영 안내 |
| `packaging/config/credential-provider.yaml.example` | credential을 포함하지 않는 기본 예제 |
| `scripts/validate-inputs.py` | lock schema, tag, revision, archive/파일명 안전성 검증 |
| `scripts/resolve-source.sh` | 공식 tag와 peeled commit 검증, detached checkout |
| `scripts/test-package.sh` | 격리된 컨테이너에서 설치·실행·수명주기 검증 |
| `scripts/assemble-release.py` | 예상 자산 집합·manifest 일치 검사, checksum 집계 |
| `scripts/generate-sbom.sh` | 검증한 최종 바이너리의 아키텍처별 SPDX JSON 생성 |
| `tests/` | 입력 경계·집계·보존 계약을 검증하는 fixture 및 tests |
| `.github/workflows/ci.yml` | PR/branch의 읽기 전용 검증 |
| `.github/workflows/release.yml` | 태그 전체 검증, 수동 빌드, provenance 및 Release |
| `.github/workflows/upstream-check.yml` | 선택적 P2 작업 |
| `LICENSE`, `NOTICE`, `SECURITY.md` | 패키징 라이선스·고지·유지보수 정책 |
| `docs/compatibility.md` | 실제 검증 결과와 범위, 미실행 항목 |
| `docs/release-runbook.md` | 태그 생성·Release 검증·실패 복구 절차 |
| `.gitignore` | source cache, output, test logs를 Git에서 제외 |

Upstream source tree와 생성한 RPM·DEB·바이너리는 Git에 커밋하지 않는다. 소스 고지는 같은 pinned upstream tree에서 가져오고 release asset으로 배포한다. 현재 SDD 문서는 보존하며 실제 동작과 달라진 설계는 근거를 남겨 갱신한다.

## 3. 명령 인터페이스 계약

후속 구현은 다음 인터페이스를 제공한다. 실제 source 선택은 lock으로 통일하고 명령 인자로 upstream tag만 바꾸어 SHA 검증을 우회할 수 있게 만들지 않는다.

```bash
# 구현 후 사용할 명령 예시
./build.sh --lock upstream.lock.json --arch amd64 --output output
./build.sh --lock upstream.lock.json --arch arm64 --output output

./build-deb.sh --input output/build/linux-amd64 --output output/packages
./build-rpm.sh --input output/build/linux-amd64 --output output/packages
./build-deb.sh --input output/build/linux-arm64 --output output/packages
./build-rpm.sh --input output/build/linux-arm64 --output output/packages
```

`build.sh --arch all`도 지원하되 두 결과를 명확히 분리한다. 입력이 없으면 `upstream.lock.json`, `--arch all`, `--output output`을 기본값으로 사용한다. `build-deb.sh`와 `build-rpm.sh`는 `--input`을 필수로 받고 manifest에서 architecture/version/revision을 읽는다. 새로운 source를 다운로드하거나 바이너리를 암묵적으로 재빌드하지 않는다.

| 반환 | 의미 |
| --- | --- |
| `0` | 요청한 산출물 및 해당 단계 검증 완료 |
| `2` | 잘못된 사용자 입력 또는 누락된 필수 옵션 |
| 그 외 nonzero | source 검증, build, packaging, test, 도구 실행 실패 |

`--help`는 Docker 없이도 사용법을 보여 준다. 작업 로그는 stdout/stderr에 기록할 수 있지만 manifest는 독립 JSON 파일로 생성하여 로그와 섞이지 않게 한다. 사용자 입력은 shell 명령 문자열에 직접 삽입하지 않고 검증된 인자나 환경 변수로 전달한다.

### 3.1 출력 디렉터리 계약

| 경로 | 내용 |
| --- | --- |
| `output/build/linux-amd64/ecr-credential-provider` | AMD64 바이너리 |
| `output/build/linux-arm64/ecr-credential-provider` | ARM64 바이너리 |
| `output/build/linux-<arch>/build-manifest.json` | 해당 바이너리의 입력 및 hash |
| `output/build/linux-<arch>/upstream-licenses/` | pinned source에서 복사한 고지 파일 |
| `output/packages/` | 파일명이 겹치지 않는 4개 패키지 |
| `output/reports/<os>-<arch>.json` | 개별 matrix 결과 |
| `output/release/` | 정규화된 최종 9개 자산 |

출력은 실행마다 격리한다. 기존 파일이 다른 입력의 결과이면 조용히 재사용하지 않는다. cache key는 source commit, toolchain/image digest, flags, architecture를 포함하며 untrusted PR cache가 publish 입력을 대체하지 못하게 한다.

### 3.2 build manifest 필드

| 필드 | 형식 / 용도 |
| --- | --- |
| `schema_version` | `1` |
| `upstream.repository`, `upstream.tag`, `upstream.commit` | 정확한 source 식별자 |
| `upstream.source_date_epoch` | upstream commit의 UTC Unix seconds |
| `package.name`, `package.version`, `package.revision` | 검증된 package 식별자 |
| `platform.os`, `platform.goarch`, `platform.deb_arch`, `platform.rpm_arch` | 명시적인 매핑 |
| `toolchain.go_version`, `toolchain.image`, `toolchain.image_digest` | 실제 사용한 도구와 이미지 |
| `build.env`, `build.flags` | CGO, CPU baseline, trimpath, version 주입 등 허용된 빌드 입력만 |
| `binary.filename`, `binary.sha256`, `binary.size` | package에 들어가야 할 payload |
| `licenses` | upstream 고지별 파일명과 SHA-256 |
| `packaging.commit`, `lock.sha256` | 패키징 source와 lock의 연결 |

전체 process 환경 변수나 credential 경로의 내용을 manifest에 복사하지 않는다. 각 packager는 manifest architecture와 ELF architecture, binary hash, license hash를 검사하고 불일치하면 실패한다.

## 4. 작업 상세

### T01 — 입력과 소스 고정

**목적:** 같은 tag 이름이 다른 source나 도구로 빌드되는 일을 방지한다.

1. 후보 `v1.37.0`을 공식 저장소에서 확인하고 tag object와 peeled commit을 구분한다. 기준 commit은 SDD §5.2에 기록되어 있다.
2. `go.mod`의 최소 `go 1.26.0`을 충족하는 정확한 Go patch를 확인한다. 공식 이미지 tag와 digest를 고정하고 실제 `go version`을 검증한다.
3. Ubuntu 22.04/Rocky 8 packager 이미지와 지원 matrix 이미지의 두 아키텍처 가용성을 확인한다. package builder는 digest로 고정한다.
4. SBOM 도구는 Go 실행 파일 분석을 지원하는 Syft를 기본 후보로 하며, 선택 버전의 공식 배포 checksum/digest를 기록한다. 실제 포맷 결과를 검토한 뒤 lock한다. [S1]
5. Maintainer 연락처는 기존 프로젝트에서 사용하는 공개 연락처 또는 소유자가 지정한 연락처를 확인한다. 조직 이름만으로 임의 이메일을 만들지 않는다.
6. lock parser는 필수 필드, SemVer, 양의 revision, SHA/digest 형식, 공식 upstream URL, 지원 architecture를 검증한다. 임의 shell을 실행하지 않는다.
7. tag/commit 불일치, schema version 미지원, source 정보 누락을 실패 처리한다. lock을 자동 수정하여 실패를 숨기지 않는다.

**완료:** 검증된 lock과 resolver, 정상 및 불일치 입력 결과가 존재한다. source 후보가 변경되면 문서의 근거 snapshot도 갱신한다. 소스·toolchain 등 빌드 필수 입력이 확정되면 T02를 진행할 수 있다. Maintainer 연락처 등 공개 package metadata가 미확정이면 T01 전체 완료와 배포 가능한 package metadata 확정을 보류하되, 독립적인 source/binary 작업을 막지 않는다.

### T02 — 빌드 및 upstream 단위 테스트

1. 고정 toolchain 컨테이너에서 module 다운로드와 검증을 수행한다. 빌드 전후 `go.mod`와 `go.sum`의 byte 동일성을 검사한다.
2. `go test ./cmd/ecr-credential-provider`를 native 환경에서 실행한다. Go module 다운로드 단계와 AWS 없이 실행 가능한 test 단계를 구분한다.
3. 두 아키텍처를 `CGO_ENABLED=0`으로 빌드한다. `main.gitVersion`에 upstream tag를 주입하고 `--version` 결과를 확인한다.
4. `file`/`readelf`로 architecture와 동적 링크 의존성을 검사한다. binary hash와 module build info를 기록한다.
5. source의 LICENSE·NOTICE·THIRD-PARTY-LICENSES를 누락 없이 출력 디렉터리로 복사하고 hash를 기록한다. 실제 포함 Go module 및 선택 toolchain의 runtime/stdlib 고지를 대조하여 보충 `BUNDLED-LICENSES`를 생성한다. 원본 고지는 수정하지 않는다.
6. 구현 편의를 위해 upstream 코드를 수정하지 않는다. 선택 버전에서 build symbol 등이 바뀌면 명세를 갱신한 후 대응한다.

**완료:** 두 바이너리, 두 build manifest, 고지 파일, targeted upstream test 결과가 존재하고 AC04·AC12를 충족한다. AC11 요청은 이 단계에서는 build binary에 대한 사전 smoke로 실행하며, 설치된 package payload를 대상으로 하는 AC11의 최종 완료는 T05에서 판단한다. compile 성공만으로 runtime test를 완료 처리하지 않는다.

### T03 / T04 — DEB와 RPM

1. T02 manifest와 hash를 검증한 후 package root를 임시 디렉터리에 구성한다.
2. SDD의 설치 파일 목록을 적용한다. 운영 config 파일을 payload에 넣지 않고 빈 config 디렉터리만 제공한다.
3. DEB는 version/revision 및 `amd64`/`arm64`, RPM은 version/release 및 `x86_64`/`aarch64`를 정확히 기록한다.
4. `ca-certificates`를 명시한다. 불필요한 systemd·kubelet·Go·AWS CLI 의존성을 추가하지 않는다.
5. DEB는 xz 압축과 root ownership을 사용한다. RPM은 기존 target에서 읽을 수 있는 v4/xz 포맷을 사용한다. 설치 테스트가 최종 판단 기준이다.
6. RPM의 strip/debug 후처리가 바이너리를 변경하지 않게 필요한 macro만 조정한다. 생성된 각 package에서 binary를 추출해 원본 hash와 비교한다.
7. 패키지에 install/remove script와 systemd unit이 생기지 않았는지 metadata를 검사한다.

**완료:** 네 개 package의 파일명·metadata·payload·license·architecture가 계약과 일치한다. 각 arch의 DEB/RPM에서 꺼낸 바이너리 hash가 일치한다.

### T05 — matrix 및 수명주기 검증

1. AMD64와 ARM64 native runner를 분리한다. 현재 public runner 후보는 `ubuntu-24.04`와 `ubuntu-24.04-arm`이며 구현 시 가용성을 재확인한다. [A1]
2. 동일 arch의 네 package 중 각 형식 package를 해당 OS 컨테이너 3종에 설치한다. 12개 조합을 모두 결과에 기록한다.
3. `ca-certificates` 등 OS 의존성 설치 단계와 네트워크 없는 binary smoke 단계를 분리한다. smoke 중에는 외부 네트워크와 IMDS 접근을 차단한다.
4. install → same-version reinstall → revision upgrade → explicit downgrade → remove → DEB purge를 검사한다. revision `N`에서 테스트 전용 `N+1` fixture로 upgrade한 뒤 `N`으로 downgrade한다. 이 fixture는 공개 asset에 포함하지 않으며 최초 revision 1의 시험을 위해 잘못된 revision 0을 만들지 않는다.
5. 실제 운영 설정 fixture와 다른 Provider fixture를 먼저 배치한다. 각 단계 뒤 byte hash·mode·존재 여부를 비교한다.
6. `--version`, 잘못된 apiVersion/kind, malformed JSON, 빈 image 요청을 각각 10초 이내 timeout으로 검증한다.
7. stdout와 stderr를 분리하여 오류 요청의 stdout가 비어 있는지 확인한다. 유효한 ECR image를 AWS 없는 성공 테스트로 사용하지 않는다.
8. 컨테이너 OS, image digest, runner architecture, kernel과 native 여부를 결과에 남긴다.

**완료:** 12조합 결과와 보존 계약의 증거가 있다. missing/skipped 조합은 pass로 집계하지 않는다.

### T06 — 배포 자산 집계

1. 최종 바이너리로 아키텍처별 SPDX JSON을 생성한다. Syft 결과에 Go module 정보가 남는지 검증하고 바이너리 SHA와 연결한다.
2. package manifest·source·toolchain·packager image·flags를 `build-info.json`으로 통합한다. test 결과는 `test-report.json`으로 별도 통합한다.
3. expected asset set을 정확히 4 package + 2 SBOM + build-info + test-report로 제한한다. 같은 이름, 빠진 arch, 다른 version/revision, 다른 packaging commit의 산출물이 섞이면 실패한다.
4. 파일명을 확정한 뒤 단일 `SHA256SUMS`를 생성한다. 이 파일에는 앞 단계의 8개 자산만 들어간다.
5. 최종 디렉터리에서 checksum을 다시 검사한다. package/SBOM hash와 build-info의 대응을 검사한다.
6. test fixture package, 임시 source archive, 로그에 남은 credential 등 예상 밖 파일은 asset set에서 제외하고, 잘못 섞였으면 검증 실패로 드러낸다.

`test-report.json`은 이 단계의 build/package 검증 결과로 고정한다. 이후 T07/T09의 attestation·publish·공개 자산 재검증 결과는 workflow summary 또는 별도 run artifact에 기록하며 Release 자산의 report/checksum을 사후 수정하지 않는다.

**완료:** `output/release/`에 SDD의 9개 파일이 정확히 존재한다. 모두 같은 입력으로 연결되며 checksum 순환 참조가 없다.

### T07 — CI, provenance, publish

PR workflow와 Release workflow는 같은 로컬 스크립트를 호출한다. YAML에 별도의 compile·package 로직을 복제하지 않는다.

| Job | 실행 환경 / 입력 | 결과 |
| --- | --- | --- |
| `validate` | read-only / lock, Git ref | 정규화된 version/revision 및 입력 검증 결과 |
| `build` | arch별 native / 검증된 source | binary, manifests, RPM·DEB |
| `verify` | 12개 OS/arch 조합 / 동일 package | OS별 report |
| `assemble` | 같은 run의 artifact ID / 모든 report | 최종 9개 자산 |
| `attest` | trusted tag / 최종 자산 | GitHub provenance |
| `publish` | trusted tag / gate 완료 | draft → 검증 → public Release |

1. 기본 workflow 권한은 `contents: read`다. job별 최소 write 권한을 설정하고 PR에 secrets/OIDC publish 권한을 주지 않는다.
2. Action commit SHA를 고정하고 기존 HAProxy workflow의 과도한 전역 write 권한을 그대로 복사하지 않는다.
3. 중간 artifact 이름은 architecture와 목적별로 구분한다. 같은 run의 예상 artifact만 가져오고 overwrite merge를 하지 않는다.
4. tag push는 `vX.Y.Z-N` 형식을 검사하고 lock과 일치해야 한다. tag commit이 검토된 main history에 포함되는지도 확인한다. manual dispatch는 artifact만 만든다.
5. branch/PR의 중복 실행 취소와 release tag 실행의 concurrency를 구분한다. release 게시 중 실행을 자동 취소하여 반쯤 게시하지 않는다.
6. GitHub artifact attestation 기능으로 최종 자산 provenance를 생성하고 verify 결과를 남긴다. 정확한 action version 및 permissions는 구현 시 공식 문서를 확인한다. [A2, A3]
7. `gh release create --verify-tag --draft`에 준하는 동작을 사용한다. 태그가 없을 때 default branch에서 자동 tag를 만들지 않는다. 모든 자산 업로드 및 digest 확인 후 공개한다. [A4]
8. 이미 공개된 tag는 덮어쓰지 않는다. 같은 draft 재개는 source와 asset hash가 같은 경우에 한한다.

**완료:** PR·manual에서 publish가 차단되고, 필수 검증 실패 시 태그 실행도 공개 Release를 만들 수 없다. 계획된 failure path와 dry-run 결과가 남아 있다.

### T08 — 운영 문서와 검증 범위

1. 현재 README의 “문서만 존재” 상태를 실제 구현 상태로 갱신한다.
2. 다운로드 파일명, checksum, `gh attestation verify` 사용법과 로컬 `.deb`/`.rpm` 설치법을 설명한다.
3. `/opt/credential-provider` 파일 계약과 운영 config를 처음 만들거나 기존 파일에 병합하는 절차를 안내한다.
4. kubelet 실행 인자와 선택한 Provider의 `v1` API, AWS SDK credential chain을 설명한다. AWS 키 또는 실제 token을 예제에 넣지 않는다.
5. 호환성 표에는 OS/arch package test, mock test, kubelet integration을 별도 열로 표시한다. 실제 시험한 kubelet patch를 기록하고 나머지는 `미검증`으로 남긴다.
6. 사전에 준비된 노드에서 private ECR pull 테스트를 수행할 경우 `imagePullSecrets` 등 다른 인증 경로 및 기존 image cache가 결과를 가리지 않도록 테스트를 설계한다. Pod 경로의 kubelet 호출을 확인한다. 단순 `docker pull`/`crictl pull` 성공을 kubelet exec Provider 검증으로 인정하지 않는다.
7. 실제 통합 환경이 없으면 `not-run`을 기록한다. 패키징 Release와 운영환경 연동 보장을 구분한다.

**완료:** 사용자가 패키지를 설치하고 환경별 연동 책임을 이해할 수 있으며, 수행하지 않은 테스트를 성공으로 표시한 항목이 없다.

### T09 — 최초 Release 실행

T01–T08의 package/release gate가 충족된 이후 진행하는 별도 실행 단계다. 이번 문서 push에 이 단계를 포함하지 않는다.

1. 모든 소스와 문서가 commit된 상태에서 선택한 upstream과 revision을 확인한다.
2. review된 main commit에 publisher tag를 생성한다. 이 단계에서는 실제 산출물 공개가 일어난다.
3. Release workflow 결과와 12조합 보고서를 확인한다.
4. 최종 9개 자산, checksum, provenance, release note의 실제 지원 범위를 확인한다.
5. 공개 asset을 다시 다운로드해 hash와 provenance를 검증한다. 정확한 Release URL과 commit을 작업 결과로 남긴다.

실제 ECR 통합 테스트를 생략했다면 그 사실을 Release에 명시한다. “모든 Kubernetes 1.26+ 지원” 같은 포괄적 표현은 사용하지 않는다.

### T10 — 선택적 upstream 추적

우선 read-only로 공식 stable release와 lock 차이를 보고하는 방식부터 구현한다. 이후 변경 PR 생성까지 위임받는 경우 tag/commit·toolchain·license diff를 함께 제안한다. 자동 merge·tag push·public Release 생성은 이 단계의 기본 기능에 포함하지 않는다.

Schedule 주기·PR 생성 권한은 T10 착수 시 정한다. 이 문서는 ChatGPT의 예약 작업을 생성하는 요청이나 설정이 아니다. GitHub token으로 생성한 PR/tag가 후속 workflow를 어떻게 트리거하는지는 구현 당시 공식 동작을 확인하고 시험한다. [A5]

## 5. 완료 보고 형식

후속 작업자는 다음 내용을 PR 설명이나 최종 보고에 남긴다.

- 완료한 T ID, 연결되는 R ID와 AC ID.
- 실제 upstream tag/commit 및 packaging commit.
- 변경 파일과 사용자에게 나타나는 결과.
- 실행한 테스트와 그 결과를 확인할 workflow/run 또는 보고서 경로.
- 실행하지 않은 테스트, 미확정 입력, 지원 범위에 미치는 영향.
- 명세에서 변경한 결정과 이유.

## 6. 작업자에게 전달할 요청문

> 이 저장소의 README, docs/SDD.md, docs/IMPLEMENTATION_PLAN.md, docs/ACCEPTANCE.md를 순서대로 읽고 T01부터 구현한다. /opt/credential-provider 설치 루트와 사용자 관리 config 보존 계약을 유지한다. T02의 출력 manifest를 먼저 확정한 뒤 T03/T04를 병렬화한다. 실제 실행 증거를 AC ID로 기록하고 미실행 검증을 통과로 표시하지 않는다. upstream tag/commit과 toolchain을 고정하고 같은 바이너리를 RPM·DEB에 넣는다. 구현 범위가 바뀌면 SDD와 수용 기준도 갱신한다. 별도로 위임된 범위가 구현·검증까지라면 T09 공개 릴리스는 수행하지 않으며, 릴리스까지 위임된 경우 T09의 필수 gate를 통과한 뒤 진행한다.

## 7. 최초 구현 전 체크 포인트

초기 문서만으로도 작업 순서와 수용 기준은 정해져 있다. 구현자는 먼저 T01에서 변동 가능한 버전 입력을 확인하고, 결과를 lock과 작업 보고에 기록하면 된다. 실제 public maintainer 연락처나 AWS 통합 테스트 환경처럼 소유자가 제공해야 하는 정보가 없으면 해당 항목을 명시적으로 남기되, 독립적인 빌드·패키징 작업은 계속 진행한다.
