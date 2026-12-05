# Credential Provider Package

Kubernetes AWS ECR Credential Provider를 공식 upstream 소스에서 빌드하여 RPM과 DEB로 배포하기 위한 **Dotguin의 비공식 패키징 프로젝트**입니다.

**현재 상태: 설계 문서만 작성되어 있습니다.** 빌드 스크립트, Dockerfile, GitHub Actions, 설치 가능한 패키지, Release는 아직 구현하거나 생성하지 않았습니다. 아래 내용은 후속 구현자가 따라야 할 명세와 계획입니다.

## 목표

- Upstream: [`kubernetes/cloud-provider-aws`](https://github.com/kubernetes/cloud-provider-aws)
- 저장소: [`Dotguin/credential-provider-package`](https://github.com/Dotguin/credential-provider-package) / public
- 패키지 이름: `ecr-credential-provider`
- 설치 루트: **`/opt/credential-provider`**
- 산출물: Linux AMD64·ARM64용 RPM·DEB 총 4개
- 배포: GitHub Releases, 통합 checksum, 아키텍처별 SBOM, 빌드 정보 및 검증 결과
- 버전: `v<upstream-version>-<package-revision>`

기존 [`haproxy-package-publisher`](https://github.com/Dotguin/haproxy-package-publisher)의 upstream 버전/패키지 revision 분리와 태그 기반 배포 정책을 계승합니다. ECR Provider는 아키텍처별로 빌드한 동일 바이너리를 RPM과 DEB에 각각 포함하는 구조로 설계합니다.

## 문서 읽는 순서

| 문서 | 내용 |
| --- | --- |
| [SDD](docs/SDD.md) | 요구사항, 설치 계약, 패키지·빌드·릴리스 설계, 호환성의 범위 |
| [구현 계획](docs/IMPLEMENTATION_PLAN.md) | 파일별 책임, 명령 인터페이스, 의존 순서, 위임 가능한 작업과 완료 기준 |
| [수용 테스트](docs/ACCEPTANCE.md) | 요구사항별 검증 방법, 증거 수준, 릴리스 차단 조건 |
| [근거 자료](docs/REFERENCES.md) | 공식 문서, 확인한 upstream 소스와 기준 commit |

여기서 SDD는 **Spec-Driven Development**, 즉 요구사항과 설계를 먼저 정하고 구현·검증을 명세에 연결하는 작업 방식을 뜻합니다. `docs/SDD.md`가 설계 기준이며, 후속 구현의 범위 변경은 해당 문서와 수용 테스트를 함께 수정하여 기록합니다.

## 설치 계약

| 경로 | 역할 |
| --- | --- |
| `/opt/credential-provider/bin/ecr-credential-provider` | kubelet이 실행하는 바이너리 |
| `/opt/credential-provider/docs/ecr-credential-provider/` | 설명서, 라이선스, 설정 예제 |
| `/opt/credential-provider/config/` | 운영자가 관리하는 설정 디렉터리 |
| `/opt/credential-provider/config/credential-provider.yaml` | 운영자가 만드는 실제 설정 파일. 패키지 소유 파일에 포함하지 않음 |

패키지의 책임은 바이너리·문서·예제 설치와 버전 관리입니다. kubelet 설정의 적용과 재시작은 운영 절차에 속합니다. 설치·업그레이드·삭제 과정에서 운영 설정과 다른 Provider의 파일이 보존되어야 합니다.

## 위임 시 시작점

1. `docs/SDD.md`의 확정 요구사항과 설계 결정을 확인합니다.
2. `docs/IMPLEMENTATION_PLAN.md`의 T01부터 시작하고 T02 완료 후 패키징 작업을 병렬화합니다.
3. 각 작업의 결과를 `docs/ACCEPTANCE.md`의 AC ID에 연결합니다.
4. 구현 및 검증 완료 후 실제 지원 범위와 사용법으로 이 README를 갱신합니다.

초기 평가 후보는 **upstream `v1.37.0`**입니다. 이는 문서 작성 시 확인한 소스 기준일 뿐, 빌드·설치·Kubernetes 연동을 검증한 버전이라는 의미는 아닙니다. 정확한 Go patch 버전과 빌드 이미지 digest 등은 T01에서 검증 후 잠급니다.

문서 기준일: **2026-12-06, Asia/Seoul**.
