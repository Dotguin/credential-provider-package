# SDD — Credential Provider Package

| 항목 | 값 |
| --- | --- |
| 문서 버전 | 0.1 |
| 상태 | 후속 구현을 위한 설계 기준. 구현 및 실행 검증 전 |
| 기준일 | 2026-12-06, Asia/Seoul |
| 프로젝트 | `Dotguin/credential-provider-package` |
| 방식 | Spec-Driven Development: 요구사항 → 설계 → 작업 → 수용 증거 |

## 1. 목적과 범위

공식 `kubernetes/cloud-provider-aws`의 ECR Credential Provider 소스를 고정된 입력으로 빌드하고, 노드에서 설치·업그레이드·삭제할 수 있는 RPM·DEB를 GitHub Releases로 제공한다. 패키징 저장소는 upstream 구현을 복사하여 별도 제품으로 개발하지 않고, 소스 선택·빌드·패키징·검증·배포를 관리한다.

이번 문서 커밋의 범위는 설계와 구현 계획이다. 후속 구현에 필요한 명령, 파일명, workflow는 명세이며 아직 존재하는 기능이 아니다. GitHub Release 및 AWS 리소스는 이번 단계에서 생성하지 않는다.

공식 사전 빌드 바이너리의 현재 배포 상태는 프로젝트의 전제 조건으로 삼지 않는다. 이 프로젝트의 목적은 **명시적인 출처와 설치 계약을 갖춘 RPM·DEB 배포**이며, upstream 바이너리 공급 상황이 바뀌어도 유지된다.

### 1.1 사용자 확정 요구사항

| ID | 요구사항 |
| --- | --- |
| U01 | 기존 HAProxy 패키징 프로젝트와 같이 public Git 저장소 `Dotguin/credential-provider-package`에서 RPM·DEB를 릴리스한다. |
| U02 | 주 설치 경로는 `/opt/credential-provider`이며 `bin`, `docs` 등으로 역할을 구분한다. |
| U03 | 독립 실행형 Provider 바이너리를 패키징한다. |
| U04 | 이번 작업은 문서 작성과 저장소 push까지다. 실제 구현은 별도 작업자에게 위임한다. |

### 1.2 이번 설계에서 채택한 기본값

다음은 U01–U04를 구체화한 설계 결정이다. 사용자 요구 자체와 구분하며, 후속 구현자가 변경해야 할 근거를 발견하면 명세와 테스트를 함께 수정한다.

- 패키지 이름은 `ecr-credential-provider`로 한다. 저장소 이름과 구분하며 최초 패키징 대상은 AWS ECR Credential Provider다.
- Linux AMD64·ARM64를 지원 대상으로 삼고, 배포판 버전별 변형 없이 아키텍처당 RPM 1개·DEB 1개를 만든다.
- 로컬 빌드 인터페이스는 Docker/Buildx 기반으로 유지한다. 패키징 도구는 `dpkg-deb`와 `rpmbuild`를 사용한다.
- 패키지 자체의 운영 설정 파일은 설치하지 않는다. 예제와 빈 `config/`만 제공한다.
- 일반적인 노드/AWS SDK credential chain 기반 private ECR 인증을 기본 운영 시나리오로 한다.
- 패키징 코드 라이선스는 Apache-2.0을 기본안으로 하고, upstream 및 포함 라이브러리의 고지는 별도로 보존한다.

### 1.3 구현 1차 범위와 후속 범위

| 단계 | 포함 사항 |
| --- | --- |
| P0 | 입력 고정, Go 빌드, RPM·DEB 4개, 설치 계약, 로컬 빌드, 기본 CI와 수용 테스트 |
| P1 | 12개 OS/아키텍처 조합 검증, SBOM·build-info·test-report·checksum, provenance, 태그 기반 Release. **최초 정식 릴리스에 필요** |
| P2 | Upstream 갱신 감지와 변경 PR 제안, 추가 기능/환경별 통합 검증 확대 |
| 별도 프로젝트 범위 | APT/YUM 저장소 호스팅·GPG 키 운영, 여러 Provider 제품 추가, AWS 계정/IAM 자동 구성 |

서비스 계정 토큰 전달, ECR Public, FIPS·특수 partition endpoint, global token은 기본 예제에 자동으로 추가하지 않는다. 선택한 upstream 버전의 기능과 별도 검증이 갖춰질 때 문서 및 테스트 범위를 확장한다.

## 2. 요구사항과 추적성

`필수`는 최초 정식 릴리스의 수용 조건이다. `계획`은 아직 실행되지 않았음을 뜻한다.

| ID | 필수 계약 | 수용 기준 |
| --- | --- | --- |
| R01 | Public 저장소에서 upstream 출처와 비공식 배포 주체를 명시 | AC01 |
| R02 | upstream tag와 실제 commit SHA, toolchain 및 빌드 이미지 입력을 고정 | AC02, AC03 |
| R03 | Linux AMD64·ARM64 바이너리와 정확한 RPM·DEB 아키텍처 metadata | AC04, AC06 |
| R04 | 아키텍처별 동일 바이너리를 두 형식에 포함하고 동적 라이브러리 의존 여부를 검사 | AC04, AC05 |
| R05 | `/opt/credential-provider` 파일·권한·소유권 계약 준수 | AC06, AC07 |
| R06 | 운영 설정 및 다른 Provider의 파일을 전체 패키지 수명주기에서 보존 | AC08 |
| R07 | 설치 스크립트에 의한 kubelet·systemd·PATH 변경 없이 설치 | AC07, AC08 |
| R08 | upstream 버전과 패키지 revision을 구분하고 공개 산출물 덮어쓰기 방지 | AC09, AC16 |
| R09 | 대상 OS 6종 × 아키텍처 2종의 설치·실행·삭제 검증 | AC10 |
| R10 | offline smoke, upstream mock test, 실제 kubelet/ECR 통합 증거를 구분 | AC11, AC12, AC19 |
| R11 | 파일명 확정 후 모든 Release 파일을 포함하는 단일 SHA256SUMS 생성 | AC13 |
| R12 | 아키텍처별 SBOM, 빌드 입력과 검증 결과, provenance 제공 | AC14, AC15 |
| R13 | PR CI, 수동 빌드, 태그 배포의 권한과 동작을 분리 | AC16, AC17 |
| R14 | upstream 고지를 보존하고 실제 포함 module·Go runtime의 누락 고지를 보완 | AC18 |
| R15 | API 호환성, 패키지 설치, 실제 kubelet 연동의 지원 주장을 증거로 구분 | AC19 |
| R16 | 변경 시 명세·구현·수용 결과를 함께 갱신하여 위임 가능한 상태 유지 | AC20 |

## 3. 구성 요소

| 구성 요소 | 입력 | 출력 / 책임 |
| --- | --- | --- |
| Source resolver | `upstream.lock.json`, 공식 Git tag | 검증된 commit의 source tree와 source metadata |
| Go builder | source, toolchain, arch | 실행 바이너리, upstream unit test 결과, 빌드 metadata |
| DEB packager | 검증된 바이너리, 문서, 패키지 revision | `.deb` 1개/arch |
| RPM packager | 동일 바이너리, 문서, 패키지 revision | `.rpm` 1개/arch |
| Verification | 패키지, OS/arch matrix | 설치/실행/수명주기 결과와 추출한 바이너리 hash |
| Release assembler | 검증된 4개 패키지와 metadata | 파일명 중복 없는 9개 Release 자산과 provenance |
| Publisher | 태그, 완성된 자산, 필수 gate 결과 | 검증된 태그의 GitHub Release |

빌드 입력과 출력 manifest를 단계 간 계약으로 사용한다. 패키징 단계가 임의로 다른 upstream을 다운로드하거나 바이너리를 다시 컴파일하지 않는다.

## 4. 설치 및 운영 계약

### 4.1 파일 배치

| 경로 | 내용 | mode | 패키지 소유 |
| --- | --- | --- | --- |
| `/opt/credential-provider/` | 공통 루트 | 0755 | 디렉터리만 |
| `bin/` | 공통 실행 파일 디렉터리 | 0755 | 디렉터리만 |
| `bin/ecr-credential-provider` | 실행 바이너리 | 0755 | 예 |
| `docs/` | 공통 문서 디렉터리 | 0755 | 디렉터리만 |
| `docs/ecr-credential-provider/` | 이 패키지의 문서 | 0755 | 예 |
| `docs/ecr-credential-provider/README.md` | 설치·연동·제거 및 호환성 안내 | 0644 | 예 |
| `docs/ecr-credential-provider/LICENSE` | upstream 라이선스 원문 | 0644 | 예 |
| `docs/ecr-credential-provider/NOTICE` | upstream 고지 | 0644 | 예 |
| `docs/ecr-credential-provider/THIRD-PARTY-LICENSES` | upstream 제3자 라이선스 고지 | 0644 | 예 |
| `docs/ecr-credential-provider/BUNDLED-LICENSES` | 실제 포함 dependency·Go runtime의 보충 고지 | 0644 | 예 |
| `docs/ecr-credential-provider/credential-provider.yaml.example` | 인증 정보가 없는 예제 | 0644 | 예 |
| `config/` | 운영 설정 보관 디렉터리 | 0755 | 디렉터리만 |
| `config/credential-provider.yaml` | 운영자가 만드는 실제 설정 | 운영자 결정 | **아니오** |

표의 상대 경로는 `/opt/credential-provider/` 아래이며 모든 패키지 소유 파일·디렉터리는 `root:root`로 설치한다. RPM은 `/opt` 자체를 `%files`에 추가하지 않는다. DEB archive를 구성할 때 생성되는 `./opt/` 같은 부모 디렉터리 entry는 허용하되, `/opt`의 소유권·권한을 별도 변경하거나 제거하는 관리 동작은 넣지 않는다. DEB packaging metadata는 표의 payload 외부에 위치하는 정상적인 패키지 내부 metadata로 취급한다.

RPM은 공통 디렉터리에 `%dir`을 사용하고 개별 파일을 명시한다. 실제 운영 설정을 `%config`, `%ghost`, DEB `conffiles`에 등록하지 않는다. 제거 시 비어 있는 패키지 소유 디렉터리가 제거되는 것은 허용하지만, 사용자 파일이나 다른 Provider 파일이 남아 있는 디렉터리는 유지되어야 한다.

`/opt` 집중 배치는 U02에 따른 프로젝트 계약이다. 이 DEB는 명시한 Ubuntu 환경에서 설치 가능한 독립 패키지로 설명하며, Debian 공식 배포판 패키징 정책 전체 준수를 주장하지 않는다.

### 4.2 수명주기

| 동작 | 결과 |
| --- | --- |
| Install | 바이너리·문서·예제·빈 디렉터리 설치 |
| Upgrade / reinstall | 패키지 소유 파일 갱신. 운영 설정은 byte 단위로 보존 |
| Downgrade | 패키지 관리자가 허용한 명시적 downgrade로 이전 파일 복구 |
| Remove / DEB purge | 패키지 소유 파일 제거. 운영 설정과 다른 Provider의 파일 보존 |

기본 구현에는 pre/post install/remove 스크립트, systemd unit, PATH 수정, `/usr/bin` symlink가 필요 없다. 파일 보존을 위해 `rm -rf /opt/credential-provider` 같은 재귀 삭제를 사용하지 않는다. 이미 관리 중인 kubelet 설정의 일괄 병합·덮어쓰기도 패키지 설치 단계에서 수행하지 않는다.

### 4.3 kubelet 연동 예제

다음은 설치되는 `.example`의 기본 내용이다. 별도의 실행 파일이나 설정 파일을 이번 문서 커밋에서 생성하는 것은 아니다.

```yaml
apiVersion: kubelet.config.k8s.io/v1
kind: CredentialProviderConfig
providers:
  - name: ecr-credential-provider
    matchImages:
      - "*.dkr.ecr.*.amazonaws.com"
      - "*.dkr.ecr.*.amazonaws.com.cn"
    defaultCacheDuration: "0s"
    apiVersion: credentialprovider.kubelet.k8s.io/v1
```

운영자가 구성할 kubelet 인자는 다음과 같다.

```text
--image-credential-provider-bin-dir=/opt/credential-provider/bin
--image-credential-provider-config=/opt/credential-provider/config/credential-provider.yaml
```

위쪽 `apiVersion`은 설정 파일 형식, Provider 내부 `apiVersion`은 kubelet과 실행 파일 간 stdin/stdout 프로토콜이다. `name`은 실행 파일명과 일치해야 한다. 기본값 `0s`는 Provider 응답에 cache duration이 없을 때의 fallback이며, 정상 응답의 `cacheDuration`을 무시하거나 모든 캐시를 비활성화하는 설정이 아니다. [K1, K2]

예제 복사는 기존 운영 파일이 없을 때만 수행하는 수동 절차로 문서화한다. 기존 파일이 있으면 운영자가 Provider 항목을 검토·병합한다. kubelet 재시작과 이미지 pull 검증은 노드 운영 절차에서 수행한다.

## 5. 버전, 소스 및 빌드 입력

### 5.1 패키지 버전

| 구분 | 형식 | 예시 |
| --- | --- | --- |
| Upstream tag | `vX.Y.Z` | `v1.37.0` |
| Package revision | 양의 정수 `N` | `1` |
| Publisher tag | `vX.Y.Z-N` | `v1.37.0-1` |
| DEB Version | `X.Y.Z-N` | `1.37.0-1` |
| RPM Version / Release | `X.Y.Z` / `N` | `1.37.0` / `1` |

초기에는 upstream 정식 `X.Y.Z`만 처리한다. prerelease·build metadata·epoch는 별도 설계 없이 허용하지 않는다. 공개 tag parsing은 `^v([0-9]+\.[0-9]+\.[0-9]+)-([1-9][0-9]*)$`를 기본으로 하되 upstream SemVer 구성요소의 선행 0도 거부한다.

동일 upstream이라도 바이너리·Go toolchain·포함 문서·패키지 metadata·빌드 방식의 변경으로 배포 결과가 달라지면 revision을 증가시킨다. 다른 upstream 버전으로 변경하면 revision은 1부터 시작한다. 공개된 tag와 Release 자산은 덮어쓰거나 재사용하지 않는다. [H1]

### 5.2 최초 평가 후보

2026-12-06에 확인한 `v1.37.0`을 최초 평가 후보로 한다. 해당 tag를 commit으로 해석한 값은 다음과 같다. 이는 확인한 소스 식별자이며 패키지 시험 결과가 아니다. [U1–U4]

```text
upstream_repository = https://github.com/kubernetes/cloud-provider-aws.git
upstream_tag        = v1.37.0
tag_object_sha      = ba4599e80d2badf7e8d1f76b3b8608085ee72e8a
upstream_commit     = f01a0ef3c40d6e108e6b4384352c83f37b9502e0
go.mod minimum      = go 1.26.0
```

T01에서 tag의 peeled commit, 요구 toolchain, 라이선스 파일, 두 아키텍처 빌드 가능성을 재확인한다. 평가 중 변경이 필요하면 명세와 lock을 수정한다. `master`, `latest`, 빌드 시점의 최신 patch 자동 선택을 릴리스 입력으로 사용하지 않는다.

### 5.3 lock 계약

후속 구현에서 `upstream.lock.json`을 단일 입력으로 만든다. 임의 shell을 실행할 수 있는 `source versions.env`보다 검증 가능한 JSON parser를 사용한다.

필수 값은 upstream repository/tag/commit, package revision, 정확한 Go patch version, Go image tag+digest, RPM·DEB builder image tag+digest, SBOM 도구 version+검증 digest, `source_date_epoch`이다. OS 검증 image도 실행 시 해석된 digest를 결과에 남긴다.

resolver는 공식 저장소의 tag를 가져와 `^{commit}`으로 해석한 값과 lock의 40자리 commit을 비교하고, 일치한 commit을 detached checkout한다. Annotated tag object SHA와 commit SHA를 혼동하지 않는다. Hash 고정은 입력 동일성을 위한 것이며 서명 검증을 수행한 것과 같다고 표기하지 않는다. 추가 archive checksum을 쓰면 검증 출처와 값을 기록한다.

`go mod download`, `go mod verify` 후 `-mod=readonly`로 빌드한다. upstream `go.mod`·`go.sum`을 임의 갱신하지 않는다. 검증된 Go 배포판/이미지와 `GOTOOLCHAIN=local`을 사용해 빌드 중 toolchain 자동 교체를 막는다. [G1]

## 6. 빌드 및 패키징

### 6.1 아키텍처와 실행 조건

| Go / release arch | DEB Architecture | RPM arch | CPU baseline |
| --- | --- | --- | --- |
| `amd64` | `amd64` | `x86_64` | `GOAMD64=v1` |
| `arm64` | `arm64` | `aarch64` | `GOARM64=v8.0` |

`Architecture: all`, `BuildArch: noarch`는 사용하지 않는다. `CGO_ENABLED=0`, `GOOS=linux`로 빌드하고 ELF의 `INTERP` 및 `NEEDED` 유무를 검사한다. 정적 링크라는 이유만으로 모든 Linux kernel·CPU·배포판에서 동작한다고 주장하지 않는다. 선택한 Go toolchain의 최소 조건과 대상 OS의 조건을 함께 기록한다. [G2]

정확한 compile 명령은 T02에서 구현하되 기본 계약은 다음과 같다.

```text
CGO_ENABLED=0 GOOS=linux GOARCH=<amd64|arm64> GOTOOLCHAIN=local
go build -mod=readonly -trimpath -buildvcs=false
  -ldflags="-s -w -X main.gitVersion=<upstream-tag>"
  -o <output-binary> ./cmd/ecr-credential-provider
```

해당 아키텍처에 맞는 CPU baseline 환경 변수도 전달한다. `main.gitVersion`은 평가 소스에 존재하는 upstream 심볼이며 새 코드 패치가 아니다. 결과의 `--version`은 upstream tag를 포함해야 하고 패키지 revision은 package metadata와 build-info에 둔다. [U5]

출처는 별도 build-info로 보존한다. `-buildvcs=false`나 stripping이 추적성을 없애는 이유가 되어서는 안 된다. 정규화된 시간과 고정 입력을 사용하되 실제 반복 빌드 비교 전에는 byte-for-byte 재현성을 달성했다고 표현하지 않는다. OS repository에서 추가 설치한 dpkg/rpm 등 도구 버전도 기록하며, 이미지 digest 고정만으로 이들 입력이 모두 고정되었다고 가정하지 않는다.

### 6.2 패키지 생성

| 항목 | DEB | RPM |
| --- | --- | --- |
| 도구 | `dpkg-deb` | `rpmbuild` |
| 기본 builder 계열 | Ubuntu 22.04, 정확한 image digest 고정 | Rocky Linux 8, 정확한 image digest 고정 |
| 압축/포맷 | `-Zxz --uniform-compression` | RPM v4, 명시적인 xz payload |
| 권한 | `--root-owner-group`, 파일별 mode 지정 | `%defattr`/`%attr`, 파일별 mode 지정 |
| 런타임 의존성 | `Depends: ca-certificates` | `Requires: ca-certificates` |
| 운영 설정 파일 | payload/conffiles에 미포함 | `%config`/`%ghost`에 미포함 |
| 서비스/maintainer script | 기본 없음 | 기본 없음 |

AWS HTTPS 인증을 위해 OS trust store를 사용하므로 `ca-certificates`를 의존성으로 선언한다. kubelet, Docker, AWS CLI, Go compiler를 설치 대상 패키지의 의존성으로 추가하지 않는다. 실제 바이너리의 native library 의존성은 ELF 검사로 확인한다. [G3, P1, P2]

RPM의 자동 strip/debug subpackage 생성 등이 바이너리를 변경하지 않도록 필요한 처리만 조정한다. 광범위하게 패키지 검증을 비활성화하지 않는다. 각 package에서 추출한 바이너리 SHA-256이 빌드 직후 값과 같아야 한다.

Upstream 고지 3개는 원문 그대로 보존한다. 여기에 실제 포함 Go module과 선택 toolchain의 runtime/stdlib 라이선스를 대조하여 누락된 고지를 `BUNDLED-LICENSES`로 보완한다. Upstream THIRD-PARTY-LICENSES가 현재 dependency 버전과 항상 일치한다고 가정하지 않으며, SBOM은 라이선스 원문을 대신하지 않는다. [U9]

로컬 도구는 build target architecture를 명시적으로 받는다. CI는 AMD64와 ARM64 native runner에서 패키징·실행 검증한다. 로컬 cross compile은 가능하지만, 타 아키텍처 packager 또는 설치 검증을 실행하는 경우에는 해당 native 환경이나 별도 설정된 emulation이 필요함을 문서화한다.

### 6.3 검증 대상

| 패키지 | 사용자 공간 검증 대상 | 아키텍처 |
| --- | --- | --- |
| DEB | Ubuntu 22.04, 24.04, 26.04 | AMD64, ARM64 |
| RPM | Rocky Linux 8, 9, 10 | x86_64, aarch64 |

총 12조합에서 같은 형식/아키텍처의 동일 package를 재사용한다. 특정 OS용으로 매번 재빌드하여 다른 바이너리를 시험하지 않는다. 최초 Release 전에 12조합을 통과하거나, 실패한 목표를 명세·README에서 명시적으로 조정하고 그 변경을 검토한다.

컨테이너 검증은 runner kernel 위에서 수행된다. 이를 해당 OS의 기본 kernel, SELinux enforcing 상태, 실제 kubelet 연동 검증으로 확대 해석하지 않는다. 해당 증거가 필요한 환경은 VM/노드 테스트 결과를 별도로 기록한다.

## 7. CI와 Release 계약

### 7.1 동작

| Workflow | Trigger | 결과 |
| --- | --- | --- |
| `ci.yml` | PR, main push | 입력 검증, 빌드/패키지/테스트. 게시 없음 |
| `release.yml` | `v*` tag push | 정확한 tag+lock 일치 확인, 전체 검증, Release 생성 |
| 수동 빌드 | `workflow_dispatch` | 선택 ref의 lock으로 동일 빌드·검증, Actions artifact만 생성 |
| `upstream-check.yml` | P2 구현 시 schedule/manual | 공식 안정 릴리스 감지 및 lock 변경 제안. 자동 package release 없음 |

Docs-only 변경은 문서 링크·명세 검사만 수행하도록 path 분기를 둔다. 릴리스 태그는 docs-only라도 전체 release gate를 우회하지 않는다. GitHub Actions 파일이 아직 없는 이번 문서 단계에서는 위 workflow가 동작한다고 표시하지 않는다.

PR 빌드는 `contents: read`와 secrets 없는 환경에서 수행한다. 변경된 코드를 실행하는 `pull_request_target` 패턴은 사용하지 않는다. Actions 참조는 구현 시 검증한 commit SHA로 고정한다. Build job은 publish 권한을 받지 않는다.

Publisher job에만 필요한 `contents: write`를 부여하고, provenance 생성 단계에 필요한 `id-token: write`, `attestations: write`는 해당 job에 제한한다. PR에서 생성한 artifact를 별도 검증 없이 Release에 승격하지 않는다. Tag가 가리키는 동일 commit의 검증된 산출물만 배포한다. [A1–A3]

### 7.2 최초 Release 자산

다음은 `v1.37.0-1`의 **계획된 파일명 예시**다.

| 파일 | 수량 |
| --- | --- |
| `ecr-credential-provider-1.37.0-1.x86_64.rpm` | 1 |
| `ecr-credential-provider-1.37.0-1.aarch64.rpm` | 1 |
| `ecr-credential-provider_1.37.0-1_amd64.deb` | 1 |
| `ecr-credential-provider_1.37.0-1_arm64.deb` | 1 |
| `sbom-linux-amd64.spdx.json` | 1 |
| `sbom-linux-arm64.spdx.json` | 1 |
| `build-info.json` | 1 |
| `test-report.json` | 1 |
| `SHA256SUMS` | 1 |

자동 생성되는 GitHub source archive를 제외하고 **9개 업로드 자산**을 기대한다. RPM에 `.elN`, DEB에 `~ubuntuN`을 붙이지 않는다. 다른 사유로 파일명을 바꾸면 checksum 생성 전에 변경을 완료한다. 기존 HAProxy 프로젝트의 checksum 덮어쓰기 교훈을 반영하여, 아키텍처별 임시 checksum을 합쳐 쓰지 않고 최종 flat directory에서 하나를 다시 생성한다. [H2]

`SHA256SUMS`는 자신을 제외한 위 8개 자산을 정렬된 파일명으로 포함한다. `build-info.json`에는 자신을 포함하는 hash를 기록하지 않는다. Build-info는 바이너리/패키지 hash와 빌드 입력, test-report는 검증 대상과 결과를 담고 모든 파일은 최종 checksum으로 연결한다.

### 7.3 metadata와 provenance

- **SBOM:** 각 architecture의 최종 바이너리를 pinned SBOM 도구로 분석한다. 정적으로 포함된 Go module 정보를 검사하고, upstream repository 전체 의존성을 실제 포함 목록과 혼동하지 않는다. Main module version이 `(devel)`로 검출되면 이를 임의 최신 버전으로 추측하지 않고, 검증한 tag/commit을 root component의 별도 provenance로 연결한다. OS trust store 등 패키지 런타임 의존성은 별도로 표시한다.
- **Build-info:** upstream tag/commit, packaging commit/tag, revision, toolchain, builder digest 및 실제 packaging 도구 버전, flags, OS/arch, binary·package·SBOM SHA-256을 기록한다. 재실행마다 달라지는 run 정보와 고정 빌드 입력을 구분한다.
- **Test-report:** matrix별 OS image/digest, architecture, host kernel, native/emulated 구분, 테스트 ID, pass/fail/not-run 및 실패 이유를 남긴다. 실행하지 않은 ECR 통합 테스트는 `not-run`으로 표시한다.
- **Provenance:** GitHub artifact attestations를 사용하여 Release 자산과 repository/workflow identity를 연결한다. GitHub attestation 서비스에 저장하고 검증 방법을 Release 안내에 기록한다. checksum만 제공하고 서명된 provenance라고 표현하지 않는다. RPM GPG 서명이나 APT repository 서명과도 구분한다. [A2]

배포할 `test-report.json`은 assemble까지의 build/package 검증 증거를 기록한 뒤 고정한다. 이후 attestation 생성, publish, 공개 자산 재다운로드 검증 결과는 workflow summary/run artifact와 Release 결과 보고에 남긴다. 이미 checksum/attestation에 포함된 보고서를 후속 결과로 수정하지 않는다. 해당 시점 이후의 AC는 보고서에서 `not-run`과 단계상 이유를 표시하며 최종 gate 결과는 후속 workflow 증거로 판단한다.

### 7.4 게시와 재시도

모든 필수 gate가 완료된 후 draft Release를 만들고 자산 전체 업로드·파일명·hash 검증을 거쳐 공개한다. 중간 실패 시 불완전한 Release를 공개하지 않는다.

공개된 동일 tag가 이미 존재하면 덮어쓰지 않고 종료한다. 동일 실행의 draft를 재개하려면 tag/commit/asset hash가 모두 일치하는지 먼저 확인하며, 다른 hash의 자산을 교체하지 않는다. 실제 변경이 필요하면 새 revision을 사용한다. 최초 release의 `latest` 지정은 명시적으로 결정하고, 이전 upstream minor에 대한 유지보수 릴리스가 최신 안내를 덮지 않게 한다.

## 8. 검증 수준과 호환성 표현

| 수준 | 의미 | 제공 가능한 주장 |
| --- | --- | --- |
| Source review | 특정 upstream의 API·Go 요구사항 확인 | 소스에서 확인한 프로토콜/입력 요구사항 |
| Package CI | OS 사용자 공간에서 설치·제거·실행 | 명시한 OS image/architecture에서 통과 |
| Mock/unit test | AWS를 호출하지 않고 프로토콜과 plugin 로직 검증 | 해당 source unit test 통과 |
| Kubelet integration | 실제 kubelet과 AWS identity로 private ECR pull | 기록한 kubelet/OS/arch/auth 방식 조합에서 통과 |

Credential Provider exec API는 Kubernetes 1.26에서 안정화되었으며 평가 소스는 `credentialprovider.kubelet.k8s.io/v1`을 요구한다. 하지만 이것만으로 모든 1.26+ 릴리스와 이 패키지의 조합을 보장하지 않는다. Upstream 프로젝트의 버전 정책과 이 저장소에서 실제 실행한 조합을 각각 기록한다. [K1, U4, U6]

기본 CI는 AWS credential 없이 동작한다. 실제 바이너리에 유효한 ECR image를 넣어 성공 응답을 요구하는 테스트는 offline 검증에 포함하지 않는다. 잘못된 protocol/kind/empty-image 오류 경로, `--version`, targeted upstream mock test를 사용한다. 실제 이미지 pull은 사전에 준비된 테스트 환경에서 별도 수행한다. [U4, U5, U7]

## 9. 미해결 입력과 변경 관리

| 항목 | 확정 시점 | 규칙 |
| --- | --- | --- |
| 첫 release의 upstream 최종 선택 | T01 | 현재 후보 `v1.37.0`을 평가하고 tag/commit 재검증 |
| Go 정확한 patch / image digest / SBOM 도구 | T01 | 구현 시 지원 상태와 공식 checksum을 확인해 lock |
| Package Maintainer 공개 연락처 | T01의 package metadata 확정 | 실제 소유자가 사용할 공개 연락처를 확인. 임의 이메일 금지. 미확정 상태에서도 source/binary 작업은 진행 가능 |
| 실제 kubelet/ECR 통합 환경 | T08 | kubelet minor/patch, OS, arch, auth 방식과 image를 명시 |
| 추가 AWS 기능 및 인증 방식 | P2 | 선택한 upstream 기능과 별도 테스트를 먼저 정의 |

이 입력들은 구현 시작 시 확인할 항목이다. 문서 단계에서 빈 값이나 예시를 실제 검증값으로 바꾸어 기록하지 않는다. 반복 확인이 필요한 외부 버전 값은 T01 lock 갱신으로 해결하며 설치 루트·설정 보존 등 사용자 확정 요구사항은 유지한다.

후속 작업의 완료 기준과 순서는 [구현 계획](IMPLEMENTATION_PLAN.md), 수용 테스트 상세는 [ACCEPTANCE.md](ACCEPTANCE.md), `[K1]` 등 근거 ID는 [REFERENCES.md](REFERENCES.md)를 따른다.
