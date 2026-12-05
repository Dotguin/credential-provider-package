# 근거 자료와 확인한 소스

확인 기준일: **2026-12-06, Asia/Seoul**. 아래는 설계에 사용한 공식 프로젝트 문서와 실제 소스다. 버전·runner·Action 동작은 구현 시 T01/T07에서 다시 확인한다. 설계에 정한 설치 경로·산출물 목록·검증 gate는 프로젝트의 선택이며, upstream 공식 지원 정책을 새로 정의하는 것이 아니다.

## 1. Upstream 소스 기준

| 항목 | 확인값 |
| --- | --- |
| 저장소 | `kubernetes/cloud-provider-aws` |
| 최초 평가 tag | `v1.37.0` |
| GitHub release 게시일 | 2026-09-01 UTC |
| Annotated tag object SHA | `ba4599e80d2badf7e8d1f76b3b8608085ee72e8a` |
| Peeled commit SHA | `f01a0ef3c40d6e108e6b4384352c83f37b9502e0` |
| `go.mod` 최소 요구 | `go 1.26.0` |
| Provider 프로토콜 | `credentialprovider.kubelet.k8s.io/v1` |
| Version 주입 | `main.gitVersion` 심볼, Cobra command의 `Version` |

이 표는 소스와 metadata 조회 결과다. 해당 버전의 패키지 빌드·설치·ECR 연동을 수행한 결과가 아니다. Release를 선택할 때는 `latest` 응답을 빌드 입력으로 사용하지 않고 정확한 tag/commit을 lock에 고정한다.

| ID | 공식 자료 | 이 설계에 사용한 내용 |
| --- | --- | --- |
| U1 | [Release v1.37.0](https://github.com/kubernetes/cloud-provider-aws/releases/tag/v1.37.0) | 평가 후보의 정식 release 식별 |
| U2 | [Git tag ref](https://api.github.com/repos/kubernetes/cloud-provider-aws/git/ref/tags/v1.37.0), [annotated tag object](https://api.github.com/repos/kubernetes/cloud-provider-aws/git/tags/ba4599e80d2badf7e8d1f76b3b8608085ee72e8a) | tag object와 실제 commit 구분 |
| U3 | [고정 commit의 go.mod](https://github.com/kubernetes/cloud-provider-aws/blob/f01a0ef3c40d6e108e6b4384352c83f37b9502e0/go.mod) | 최소 Go 버전과 dependency 정보 |
| U4 | [고정 commit의 plugin.go](https://github.com/kubernetes/cloud-provider-aws/blob/f01a0ef3c40d6e108e6b4384352c83f37b9502e0/cmd/ecr-credential-provider/plugin.go) | stdin/stdout 처리, v1 검증, error 경로 |
| U5 | [고정 commit의 main.go](https://github.com/kubernetes/cloud-provider-aws/blob/f01a0ef3c40d6e108e6b4384352c83f37b9502e0/cmd/ecr-credential-provider/main.go) | gitVersion, empty-image 오류, ECR 요청, TTL 계산 |
| U6 | [고정 commit의 프로젝트 README](https://github.com/kubernetes/cloud-provider-aws/blob/f01a0ef3c40d6e108e6b4384352c83f37b9502e0/docs/README.md) | 프로젝트의 Kubernetes release 호환성 보장 범위 |
| U7 | [고정 commit의 plugin_test.go](https://github.com/kubernetes/cloud-provider-aws/blob/f01a0ef3c40d6e108e6b4384352c83f37b9502e0/cmd/ecr-credential-provider/plugin_test.go) | fake plugin으로 정상 v1 응답 및 오류 테스트 |
| U8 | [AWS Cloud Provider Credential Provider 안내](https://cloud-provider-aws.sigs.k8s.io/credential_provider/) | 설치 인자와 AWS SDK credential chain 설명. live 문서의 추가 기능은 선택 tag에 포함되는지 별도 확인 |
| U9 | [고정 commit의 THIRD-PARTY-LICENSES](https://github.com/kubernetes/cloud-provider-aws/blob/f01a0ef3c40d6e108e6b4384352c83f37b9502e0/THIRD-PARTY-LICENSES) | 원본 보존 대상. 과거 dependency 버전의 항목이 포함되어 있으므로 실제 포함 모듈·toolchain의 고지를 추가 대조 |

## 2. kubelet API와 cache 의미

| ID | 공식 자료 | 확인할 내용 |
| --- | --- | --- |
| K1 | [Configure a kubelet image credential provider](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-credential-provider/) | exec plugin 구조, kubelet 인자, 설정/프로토콜 API, feature별 조건 |
| K2 | [CredentialProvider v1 API](https://kubernetes.io/docs/reference/config-api/kubelet-credentialprovider.v1/), [Kubelet Configuration v1](https://kubernetes.io/docs/reference/config-api/kubelet-config.v1/) | response cacheDuration 우선, 누락 시 defaultCacheDuration fallback |

`v1` API의 존재를 모든 Kubernetes/Provider 조합의 검증 완료 근거로 사용하지 않는다. 서비스 계정 토큰 등 새 기능은 `v1`이라는 문자열만으로 호환성을 판단할 수 없으므로 별도 기능 조건과 테스트를 확인한다.

## 3. 빌드와 패키지 형식

| ID | 공식 자료 | 확인할 내용 |
| --- | --- | --- |
| G1 | [Go toolchains](https://go.dev/doc/toolchain), [go mod verify](https://go.dev/ref/mod#go-mod-verify) | toolchain 자동 선택 제어, module cache 검증의 의미 |
| G2 | [Go minimum requirements](https://go.dev/wiki/MinimumRequirements) | 선택한 Go 버전의 OS/CPU 최소 조건 및 emulation 관련 제한 |
| G3 | [crypto/x509 SystemCertPool](https://pkg.go.dev/crypto/x509#SystemCertPool) | 시스템 certificate pool 사용 |
| P1 | [dpkg-deb 공식 manpage](https://manpages.debian.org/bookworm/dpkg/dpkg-deb.1.en.html) | archive 생성, xz 압축, uniform compression, root ownership |
| P2 | [RPM v4 format](https://rpm.org/docs/latest/manual/format_v4.html), [RPM spec format](https://rpm.org/docs/latest/manual/spec.html) | package 포맷, 파일 소유권, `%dir`, `%attr`, license 처리 |
| S1 | [Syft의 Go 분석](https://oss.anchore.com/docs/capabilities/go/), [SBOM 출력 형식](https://oss.anchore.com/docs/guides/sbom/formats/), [Syft 설치](https://oss.anchore.com/docs/installation/syft/) | Go binary module 분석, SPDX JSON, 공식 도구 배포 검증 |

고정된 컨테이너 image digest만으로 OS repository에서 설치되는 모든 빌드 도구까지 고정되는 것은 아니다. 후속 구현은 실제 dpkg/rpm 등 도구 버전을 build-info에 기록하고, 완전 재현성을 주장하려면 패키지 저장소 snapshot 또는 준비된 builder image까지 함께 고정하고 반복 빌드를 비교해야 한다.

## 4. GitHub Actions 및 배포

| ID | 공식 자료 | 확인할 내용 |
| --- | --- | --- |
| A1 | [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) | public repository의 AMD64/ARM64 native runner |
| A2 | [Using artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations), [Attestation 개념](https://docs.github.com/en/actions/concepts/security/artifact-attestations) | 기능 가용성, job 권한, 생성과 identity 검증 |
| A3 | [Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use) | untrusted code, action SHA pinning, job 권한 |
| A4 | [gh release create](https://cli.github.com/manual/gh_release_create) | `--verify-tag`, draft 및 asset 업로드 동작 |
| A5 | [Triggering a workflow](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow) | token 기반 이벤트의 실행 조건, manual 및 schedule 동작 |
| A6 | [Upload artifact migration guide](https://github.com/actions/upload-artifact/blob/main/docs/MIGRATION.md) | artifact 이름 충돌, immutable artifact, 집계 시 주의점 |

Action의 major tag만 복사하지 않고 구현 시 공식 action의 검증된 full commit SHA를 사용한다. Attestation은 artifact 출처를 연결하는 기능이며 RPM 내부 GPG 서명 또는 APT/YUM 저장소 metadata 서명과는 다르다.

## 5. 기존 Dotguin 프로젝트에서 계승한 정책

참고 저장소 기준 commit: `eb6d34edc6c2c3c3752e8a7529c68dd8a9e14180`.

| ID | 자료 | 반영 사항 |
| --- | --- | --- |
| H1 | [HAProxy README](https://github.com/Dotguin/haproxy-package-publisher/blob/eb6d34edc6c2c3c3752e8a7529c68dd8a9e14180/README.md) | upstream version과 package revision 분리, Docker 빌드, tag 기반 Release |
| H2 | [Release workflow](https://github.com/Dotguin/haproxy-package-publisher/blob/eb6d34edc6c2c3c3752e8a7529c68dd8a9e14180/.github/workflows/release.yml), [checksum 수정 commit](https://github.com/Dotguin/haproxy-package-publisher/commit/eb6d34edc6c2c3c3752e8a7529c68dd8a9e14180) | target별 checksum 충돌 방지, 최종 파일명 기준 단일 checksum 생성 |
| H3 | [HAProxy DEB builder](https://github.com/Dotguin/haproxy-package-publisher/blob/eb6d34edc6c2c3c3752e8a7529c68dd8a9e14180/Dockerfile-deb) | 기존 Maintainer는 로컬 빌드용 placeholder이므로 새 public package 연락처의 근거로 사용하지 않음 |

기존 프로젝트의 OS별 binary build, 전역 `contents: write`, maintainer placeholder를 그대로 복사하지 않는다. 이 프로젝트의 아키텍처별 공통 바이너리, 최소 권한, 공개 package metadata 계약에 맞게 구현한다.

## 6. 이번 문서 단계에서 확인하지 않은 항목

- ECR Credential Provider의 실제 compile·unit test 실행 결과.
- Go patch 및 builder 이미지의 최종 선택과 digest.
- 생성한 RPM·DEB의 설치 및 lifecycle 결과.
- Kubernetes 노드와 AWS identity를 사용한 실제 ECR 이미지 pull.
- GitHub Actions 실행, artifact attestation 생성, public Release 발행.

위 항목은 후속 구현의 작업 및 수용 기준으로 연결되어 있다. 확인된 소스 사실, 프로젝트 설계 결정, 아직 수행하지 않은 검증을 분리하여 유지한다.
