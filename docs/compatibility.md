# 호환성 및 테스트

| 패키지 | 컨테이너 검증 대상 | 네이티브 아키텍처 |
| --- | --- | --- |
| DEB | Ubuntu 22.04, 24.04, 26.04 | AMD64, ARM64 |
| RPM | Rocky Linux 8, 9, 10 | x86_64, aarch64 |

CI는 같은 형식과 아키텍처의 패키지를 해당 OS 세 종류에 설치합니다. 설치, 재설치, 다음 revision으로 업그레이드, 원래 revision으로 다운그레이드, 제거를 시험합니다. DEB는 purge까지 확인합니다. 매 단계에서 운영 설정과 다른 Provider 파일의 내용·권한·소유권을 비교합니다. 각 조합의 결과, 이미지 digest와 커널은 해당 실행의 `test-report.json`에 기록합니다. [Package CI 실행 기록](https://github.com/Dotguin/credential-provider-package/actions/workflows/ci.yml)

## 로컬 검증

Linux에서 Git, Python 3.11 이상, Docker daemon과 Buildx가 필요합니다. 패키지를 시험할 아키텍처의 네이티브 호스트에서 새 출력 경로를 사용합니다. ARM64 호스트에서는 아래의 `amd64`를 `arm64`로 바꿉니다.

```bash
python3 -m unittest discover -s tests
python3 scripts/check-doc-links.py
bash scripts/build-candidate.sh amd64 output/native-amd64
./scripts/test-package.sh --arch amd64 --target ubuntu-24.04 \
  --input output/native-amd64/packages --fixtures output/native-amd64/fixtures \
  --output output/native-amd64/reports
```

빌드에서는 upstream Provider 단위 테스트를 실행합니다. 패키지 테스트는 OS 의존성을 설치한 뒤 네트워크 없이 설치된 바이너리의 `--version`, 잘못된 JSON, 지원하지 않는 API 버전과 kind, 빈 이미지 요청을 실행합니다. 테스트용 다음 revision 패키지는 `fixtures/`에 생성하며 배포 자산에서 제외합니다. `test-report.json`의 `AC07`–`AC11`은 설치 파일 계약, 수명주기, 버전 처리, OS 조합, 오프라인 실행 결과입니다.

## Kubelet과 private ECR 연동

컨테이너 시험은 runner 커널을 공유합니다. 실제 노드의 커널, SELinux 정책, `/opt`의 `noexec` 마운트 및 kubelet과 private ECR 연동은 노드에서 검증합니다. Provider 요청 API는 `credentialprovider.kubelet.k8s.io/v1`입니다.

1. 노드 OS·커널·아키텍처, kubelet 패치 버전, Provider 버전 및 AWS 인증 방식을 기록합니다.
2. [설치 안내](../packaging/docs/README.md)에 따라 노드에 Provider를 설치하고 kubelet을 구성합니다.
3. 사전 이미지 캐시와 `imagePullSecrets` 등 다른 인증 경로의 영향이 없는 테스트 Pod로 private ECR 이미지를 가져옵니다. Pod 이벤트와 kubelet 로그에서 Provider 호출과 pull 성공을 확인합니다.
4. 업그레이드나 롤백 후 같은 확인을 반복합니다. 보고서와 로그에서 토큰과 비밀번호를 제거합니다.

실제 노드 연동 결과가 준비되기 전까지 릴리스의 `test-report.json`에는 이 검증이 `not-run`으로 표시됩니다.
