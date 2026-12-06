# 호환성 및 검증 결과

빌드 기준은 upstream `v1.37.0`, 커밋 `f01a0ef3c40d6e108e6b4384352c83f37b9502e0`, Go `1.26.11`입니다. 두 아키텍처의 정적 ELF를 만들고 SPDX 2.3 SBOM에서 각 바이너리의 Go 의존 모듈 51개를 확인했습니다. GitHub Actions의 AMD64·ARM64 native runner에서 upstream fake-plugin 단위 테스트와 빌드 직후 offline smoke 테스트를 실행했습니다. [검증 실행](https://github.com/Dotguin/credential-provider-package/actions/runs/47632084393)

| OS 이미지 | AMD64 설치·수명주기·실행 | ARM64 설치·수명주기·실행 |
| --- | --- | --- |
| Ubuntu 22.04 | 통과 | 통과 |
| Ubuntu 24.04 | 통과 | 통과 |
| Ubuntu 26.04 | 통과 | 통과 |
| Rocky Linux 8 | 통과 | 통과 |
| Rocky Linux 9 | 통과 | 통과 |
| Rocky Linux 10 | 통과 | 통과 |

12개 조합에서 설치, 동일 버전 재설치, revision 업그레이드와 다운그레이드, 제거 및 offline smoke를 통과했습니다. Ubuntu 6개 조합에서는 purge도 확인했습니다. 테스트별 kernel, 아키텍처 및 이미지 digest는 릴리스 후보의 `test-report.json`에 기록했습니다. [릴리스 후보 자산](https://github.com/Dotguin/credential-provider-package/actions/runs/47632084393/artifacts/15979968960)

패키지 테스트는 runner의 Linux kernel 위에서 대상 OS의 컨테이너 사용자 공간을 실행합니다. 이 결과로 OS 기본 kernel이나 SELinux 정책을 검증할 수는 없습니다.

**Kubelet과 private ECR 연동은 미검증입니다.** Provider는 `credentialprovider.kubelet.k8s.io/v1` 요청을 처리합니다. 실제 kubelet patch, 노드 OS·architecture, AWS 인증 방식, image cache 조건 및 Pod 이벤트는 별도 노드 검증 후 기록합니다.
