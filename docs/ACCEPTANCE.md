# 수용 테스트 및 완료 기준

**현재 결과: 전 항목 미실행.** 이 문서는 후속 구현의 시험 계획이다. 문서의 기술 검토 및 링크 확인은 RPM·DEB 빌드나 운영환경 검증을 대신하지 않는다.

## 1. Gate의 의미

| Gate | 필수 증거 | 완료로 인정하지 않는 것 |
| --- | --- | --- |
| G0 설계 | 파일 계약·요구사항·작업·AC 연결 | 구현 완료라는 표현 |
| G1 빌드 | 고정 입력, 두 binary, targeted unit test, ELF 검사 | cross compile만 성공 |
| G2 패키지 | 네 package, 12개 OS/arch install/execute/lifecycle 결과 | 한 OS 결과를 다른 OS에 복사 |
| G3 배포 | 9개 자산, checksum, SBOM, provenance, publish 권한 분리 | 단순 파일 업로드 |
| G4 운영 연동 | 실제 kubelet/OS/arch/auth/image pull 증거 | Docker 또는 CRI 단독 pull 성공 |

최초 패키지 Release에는 G1–G3가 필수다. G4는 실제 클러스터 연동 지원을 주장할 때 필수이며, 환경이 없으면 Release와 호환성 표에 `not-run`을 명시한다. 단순 패키지 설치 지원과 실제 클러스터 지원 범위를 구분한다.

## 2. 요구사항별 수용 조건

| ID | 대상 / 연결 요구 | 수행 및 기대 결과 |
| --- | --- | --- |
| AC01 | 저장소·문서 / R01 | public 여부와 upstream URL, Dotguin의 비공식 패키징임을 확인. 현재 상태와 실제 구현 상태가 일치 |
| AC02 | 소스 고정 / R02 | 공식 tag의 peeled commit과 lock 일치. 의도적으로 다른 SHA를 넣으면 다운로드/빌드가 실패하고 lock을 자동 변경하지 않음 |
| AC03 | toolchain·modules / R02 | 실제 Go patch 및 image digest 기록. 낮은 toolchain·잘못된 digest 거부. `go mod verify` 성공, go.mod/go.sum 변경 없음 |
| AC04 | binary / R03·R04 | AMD64/ARM64 ELF가 metadata와 일치. INTERP 및 동적 NEEDED 없음. CPU baseline과 `--version` 확인 |
| AC05 | payload 동일성 / R04 | arch별 build binary, DEB 추출 binary, RPM 추출 binary의 SHA-256이 모두 같음 |
| AC06 | metadata·배치 / R03·R05 | 이름/version/revision/arch 및 파일 mode/owner 일치. RPM의 `/opt` 직접 소유 없음; DEB의 정상 부모 디렉터리 entry는 허용. `/opt` 별도 변경 없음. 실행 파일은 0755, 문서는 0644, root:root |
| AC07 | 설치 부작용 / R05·R07 | 설치 목록에 지정한 payload만 존재. maintainer script/systemd unit/PATH 변경/symlink 없음. 실제 운영 config 파일 미포함 |
| AC08 | 수명주기 / R06·R07 | install/reinstall/upgrade/downgrade/remove/purge 후 사용자 config 및 다른 Provider fixture의 내용·권한이 그대로 유지 |
| AC09 | 버전 정책 / R08 | vX.Y.Z-N에서 올바른 metadata 파생. 잘못된 형식·revision 0·선행 0·tag/lock 불일치 거부. revision 증분 비교 정상 |
| AC10 | 12개 matrix / R09 | 각 OS/arch별 package install, runtime smoke, remove 성공. image digest, host kernel, native 여부 및 결과 기록 |
| AC11 | offline binary smoke / R10 | 외부 네트워크 없이 version 및 오류 요청 검증. 10초 timeout 이내 종료, 오류 시 stdout 비어 있음, nonzero 및 stderr 진단 |
| AC12 | 정상 프로토콜 mock / R10 | pinned source의 `go test ./cmd/ecr-credential-provider` 성공. fake plugin을 이용한 정상 v1 serialization test 포함 |
| AC13 | 자산·checksum / R11 | 최종 9개 asset. SHA256SUMS는 자신을 제외한 8개를 정확히 포함. 누락·중복·이름 변경·byte 변조를 탐지 |
| AC14 | metadata/SBOM / R12 | 두 SPDX JSON 파싱 및 Go module 존재 확인. source·arch·binary/package hash 대응. build-info/test-report schema 및 비순환 참조 확인 |
| AC15 | provenance / R12 | trusted workflow의 최종 release asset에 대한 attestation 생성 및 repository identity 검증. 변조된 파일 검증 실패 |
| AC16 | Release 경계 / R08·R13 | PR/manual에서는 게시하지 않음. tag에만 publish. 검증 실패·불완전 artifact·기존 공개 tag에서 publish/overwrite 차단 |
| AC17 | CI 권한 / R13 | PR/build는 contents:read, secret/OIDC publish 권한 없음. publisher/attestation job에만 필요한 write. action SHA 고정 |
| AC18 | 라이선스 / R14 | upstream LICENSE/NOTICE/THIRD-PARTY-LICENSES가 source와 hash 동일. 실제 포함 Go module 및 runtime/stdlib에 누락된 고지는 BUNDLED-LICENSES로 보완. packaging 라이선스와 upstream 고지를 구분 |
| AC19 | 지원 표현 / R10·R15 | API·OS install·runtime·kubelet integration을 각각 표시. 실행하지 않은 조합은 not-run/미검증. 실제 ECR 검증은 별도 증거 요구 |
| AC20 | 위임 완료성 / R16 | 모든 T 작업에 결과/미완료 이유 기록. SDD·README·운영 예제·구현·AC 사이 경로 및 버전 계약 일치 |

## 3. Matrix 상세

아래의 모든 행은 문서 작성 시 **planned** 상태다. 네 package 중 해당 format/architecture의 동일 package를 세 OS에서 시험한다.

| OS | DEB/RPM | Native architecture | 필수 확인 |
| --- | --- | --- | --- |
| Ubuntu 22.04 | DEB | amd64 | install, execute, lifecycle |
| Ubuntu 22.04 | DEB | arm64 | install, execute, lifecycle |
| Ubuntu 24.04 | DEB | amd64 | install, execute, lifecycle |
| Ubuntu 24.04 | DEB | arm64 | install, execute, lifecycle |
| Ubuntu 26.04 | DEB | amd64 | install, execute, lifecycle |
| Ubuntu 26.04 | DEB | arm64 | install, execute, lifecycle |
| Rocky Linux 8 | RPM | x86_64 | install, execute, lifecycle |
| Rocky Linux 8 | RPM | aarch64 | install, execute, lifecycle |
| Rocky Linux 9 | RPM | x86_64 | install, execute, lifecycle |
| Rocky Linux 9 | RPM | aarch64 | install, execute, lifecycle |
| Rocky Linux 10 | RPM | x86_64 | install, execute, lifecycle |
| Rocky Linux 10 | RPM | aarch64 | install, execute, lifecycle |

패키지 관리자의 실제 의존성 해결을 거쳐 `ca-certificates`와 함께 설치되는지를 검사한다. `--nodeps`, `--force-depends`로 실패를 우회한 결과는 install 통과로 인정하지 않는다. 설치 준비에는 OS repository 접근이 필요할 수 있고, 이후 offline smoke와는 별도 단계다.

Rocky Linux의 SELinux enforcing 및 `/opt`의 `noexec` mount 같은 노드 조건은 컨테이너 시험으로 검증되지 않는다. 실제 노드 시험 시 해당 조건을 기록한다. 실행 제한이 있으면 운영 정책에 맞는 해결책을 검토하며 패키지가 mount/SELinux 정책을 자동 수정하지 않는다.

## 4. 운영 설정 보존 시나리오

설치 전 격리된 테스트 root에 다음 fixture를 둔다.

- `/opt/credential-provider/config/credential-provider.yaml`: 실제 credential이 없는 운영 설정 모형, mode `0640`.
- `/opt/credential-provider/bin/other-provider`: 다른 패키지가 소유한다고 가정한 파일, mode `0755`.
- `/opt/credential-provider/docs/other-provider/README.md`: 다른 Provider의 문서.

각 fixture의 SHA-256, mode, owner를 기록하고 다음 순서 후 매번 비교한다.

1. 대상 package 설치.
2. 동일 version/revision 재설치.
3. 같은 upstream의 다음 revision fixture로 업그레이드.
4. 패키지 관리자의 명시적 downgrade 기능으로 원래 revision 복구.
5. package 제거. DEB는 이어서 purge까지 확인.

기대 결과는 ECR package 소유 파일만 제거되고 모든 fixture가 그대로 남는 것이다. 빈 디렉터리만 있는 별도 scenario에서는 해당 디렉터리가 남거나 패키지 관리자의 정상 동작으로 제거되는 것을 허용한다. 실사용 `/opt`나 호스트 kubelet 설정을 시험 대상으로 삼지 않는다.

## 5. AWS 없는 binary 검증

### 5.1 실행 환경

설치된 바이너리 자체를 실행한다. 새 임시 사용자 환경에서 AWS credential 환경 변수를 제거하고 `AWS_EC2_METADATA_DISABLED=true`를 설정한다. 공유 AWS 설정·credential 파일이 보이지 않는 임시 경로를 사용한다. 외부 네트워크가 차단된 container/namespace에서 stdin EOF와 10초 timeout을 명시한다.

### 5.2 요청과 기대값

| 요청 | 기대값 |
| --- | --- |
| `--version` | exit 0, 정확한 upstream tag 포함. 빈 값/unknown 불허 |
| malformed JSON | nonzero, stdout empty, stderr에 parser 오류 |
| 올바른 JSON + 미지원 API version | nonzero, stdout empty, group version 오류 |
| v1 + 잘못된 kind | nonzero, stdout empty, kind 오류 |
| v1 CredentialProviderRequest + 빈 image | nonzero, stdout empty, empty-image 오류 |

빈 image 요청의 형태는 다음과 같다.

```json
{
  "apiVersion": "credentialprovider.kubelet.k8s.io/v1",
  "kind": "CredentialProviderRequest",
  "image": ""
}
```

평가 source에서는 빈 image가 AWS client 사용 전에 실패한다. `nginx` 등 비 ECR 이름도 인증 없는 정상 응답을 보장하지 않으므로 성공 smoke fixture로 사용하지 않는다. 정상 응답 serialization은 upstream fake-plugin test로 검증한다. [U4, U5, U7]

오류 문구 전체의 byte 일치에 불필요하게 의존하지 않는다. 오류 종류·exit code·stdout 분리와 timeout을 핵심으로 검사하며, pinned source의 안정적인 주요 메시지만 확인한다.

## 6. Release 실패 경로

최초 공개 전에 다음 조건이 fail-closed로 동작하는지 확인한다.

| 조건 | 기대 동작 |
| --- | --- |
| upstream SHA가 lock과 다름 | build 전 중단 |
| Git tag와 package revision이 다름 | publish 전 중단 |
| 한 architecture package가 없음 | assemble 실패 |
| 같은 이름의 asset 두 개 존재 | overwrite 없이 assemble 실패 |
| 기존 다른 실행의 package가 섞임 | source/packaging commit 검사 실패 |
| matrix 하나가 fail/not-run | G2 실패, 최초 정식 Release 차단 |
| checksum에 없는 asset 존재 | asset set 검사 실패 |
| manifest와 payload hash 불일치 | packaging/assemble 실패 |
| 이미 공개된 동일 tag 존재 | 공개 asset 교체 없이 종료 또는 명시적 실패 |
| 업로드 중 실패 | draft 상태 유지, 불완전 공개 방지 |
| 수동 workflow 실행 | 검증 artifact만 생성 |
| PR workflow 실행 | publish/attestation 쓰기 경로 진입 불가 |

이 검증을 위해 실제 운영 Release를 오염시키지 않는다. 집계·입력·publish 조건은 fixture 또는 게시 없는 dry-run으로 검증하고, 최초 실제 Release는 T09에서 수행한다.

## 7. 실제 kubelet/ECR 통합 검증

이 테스트는 패키지 CI의 offline test와 다르다. 사용할 노드와 테스트용 ECR repository·AWS identity는 사전에 준비되어 있어야 하며 자격증명을 package나 public CI에 저장하지 않는다.

1. OS·arch·kernel·kubelet patch·Provider tag/revision·인증 방식을 기록한다.
2. 패키지를 설치하고 `/opt/credential-provider`의 예제를 운영 설정에 검토·적용한다.
3. kubelet이 지정한 Provider binary와 config를 사용하는지 확인한다.
4. 다른 `imagePullSecrets` 또는 별도 credential provider의 영향이 없는 테스트 Pod로 private ECR 이미지를 pull한다. 사전 cache만으로 성공하지 않도록 검증한다.
5. kubelet 실행 경로와 pull 성공을 확인하고, 로그의 token/password/Authorization 값은 보고서에 남기지 않는다.
6. 같은 환경에서 명시적인 패키지 업그레이드/rollback 후 필요한 재검증을 수행한다.

`docker pull`, AWS CLI의 token 발급, `crictl pull`은 보조 점검일 수 있으나 kubelet이 이 exec Provider를 호출했다는 증거를 대신하지 않는다. AWS/온프레미스 모두에서 운영할 계획이어도 실제 시험한 인증 방식만 검증 완료로 표시한다.

## 8. 보고서 형식과 최종 완료 조건

`test-report.json`은 schema version, package identity, source/packaging commit, 시험 시간, matrix 행별 OS image/digest·arch·kernel·native 여부, AC 결과, 통합 검증 상태를 포함한다. 상태 값은 `pass`, `fail`, `not-run`으로 정규화하고 `not-run`에는 이유를 기록한다.

배포 report는 assemble 시점의 build/package 결과로 고정한다. 그 이후 실행되는 AC15, publish 및 공개 자산 재검증 결과는 workflow summary/run artifact와 최종 Release 보고를 증거로 사용한다. Release report에는 해당 단계가 이후에 실행됨을 이유로 남기고, checksum·attestation 생성 후 report를 갱신하지 않는다.

선택한 source, toolchain, package, release의 연결이 보고서에서 추적 가능해야 한다. 원본 로그는 CI artifact로 남길 수 있지만 AWS token·개인 AWS 설정·전체 환경 변수는 수집하지 않는다.

최종 구현 보고는 G1–G3의 결과와 G4의 실행 여부를 별도로 제시한다. 문서 기준을 바꿔 실패를 사후에 통과로 바꾸지 않으며, 지원 범위 변경이 필요하면 구현과 함께 SDD·README·수용 기준에 근거를 기록한다.
