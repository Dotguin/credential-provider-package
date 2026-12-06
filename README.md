# Credential Provider Package

공식 `kubernetes/cloud-provider-aws` 소스에서 AWS ECR Credential Provider를 빌드해 Linux AMD64·ARM64용 RPM과 DEB로 만드는 **Dotguin의 비공식 패키징 프로젝트**입니다. 첫 빌드의 upstream은 `v1.37.0`이며 패키지 revision은 `1`입니다. 소스 커밋, Go 버전, 빌더 및 시험 이미지 digest는 [lock 파일](upstream.lock.json)에 고정합니다.

## 설치

공개 릴리스가 생성되면 [GitHub Releases](https://github.com/Dotguin/credential-provider-package/releases)에서 아키텍처에 맞는 패키지와 `SHA256SUMS`를 받습니다. 릴리스 자산을 모두 받은 디렉터리에서 `sha256sum -c SHA256SUMS`를 실행합니다. 개별 파일의 provenance는 `gh attestation verify <파일> --repo Dotguin/credential-provider-package`로 확인할 수 있습니다.

```bash
# Ubuntu AMD64
sudo apt install ./ecr-credential-provider_1.37.0-1_amd64.deb

# Rocky Linux x86_64
sudo dnf install ./ecr-credential-provider-1.37.0-1.x86_64.rpm
```

ARM64에서 DEB 파일명은 `ecr-credential-provider_1.37.0-1_arm64.deb`, RPM 파일명은 `ecr-credential-provider-1.37.0-1.aarch64.rpm`입니다.

| 경로 | 역할 |
| --- | --- |
| `/opt/credential-provider/bin/ecr-credential-provider` | kubelet이 실행하는 바이너리 |
| `/opt/credential-provider/docs/ecr-credential-provider/` | 운영 안내, 라이선스, 설정 예제 |
| `/opt/credential-provider/config/credential-provider.yaml` | 운영자가 만드는 설정 |

설치·업그레이드·제거 시 운영 설정과 다른 Provider 파일을 보존합니다. 예제 적용, kubelet 실행 인자, AWS SDK 자격 증명 체인은 [패키지 운영 안내](packaging/docs/README.md)를 참고하세요. 실제로 실행한 조합은 [호환성 표](docs/compatibility.md)에 기록합니다.

## 로컬 빌드

Linux에서 Git, Python 3.11 이상, Docker daemon과 Buildx를 사용합니다. 새 출력 디렉터리에서 실행합니다.

```bash
./build.sh --arch all --output output
./build-deb.sh --input output/build/linux-amd64 --output output/packages
./build-rpm.sh --input output/build/linux-amd64 --output output/packages
```

`build.sh --arch all`은 두 아키텍처의 정적 ELF 바이너리를 만듭니다. `--arch arm64`로 빌드한 결과만 만들 수도 있습니다. 패키저는 입력 manifest의 architecture와 binary·license hash를 재검증합니다. 다른 아키텍처의 packager 실행에는 해당 native 호스트 또는 별도로 설정한 emulation이 필요합니다. 릴리스 수용 테스트는 native 실행 결과를 요구합니다.

## 설계와 검증

| 문서 | 내용 |
| --- | --- |
| [SDD](docs/SDD.md) | 요구사항, 설치·패키지·릴리스 설계 |
| [구현 계획](docs/IMPLEMENTATION_PLAN.md) | 작업 순서, 명령 인터페이스와 산출물 |
| [수용 테스트](docs/ACCEPTANCE.md) | 수용 조건, 증거 수준, 릴리스 차단 조건 |
| [릴리스 운영](docs/release-runbook.md) | CI, self-hosted runner, 태그 릴리스 및 재시도 |
| [근거 자료](docs/REFERENCES.md) | upstream 소스와 공식 문서 |
