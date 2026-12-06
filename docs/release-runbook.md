# 릴리스 운영

PR과 `main` push는 읽기 전용 검증을 수행합니다. 문서만 변경한 경우 lock, 스크립트 검사, 기존 문서 링크를 확인합니다. Actions의 Package release 수동 실행은 선택한 ref에 대해 후보 자산을 만들고 Actions artifact에 저장합니다. 릴리스 게시는 lock과 일치하는 태그 push에서 시작됩니다.

## Self-hosted runner

기본 native runner는 `ubuntu-24.04`와 `ubuntu-24.04-arm`입니다. 두 아키텍처를 독립적으로 self-hosted runner로 전환할 수 있습니다.

| 저장소 Actions 변수 | 값 | Runner |
| --- | --- | --- |
| `CREDENTIAL_PROVIDER_SELF_HOSTED_AMD64` | `true` | Linux x64 |
| `CREDENTIAL_PROVIDER_SELF_HOSTED_ARM64` | `true` | Linux ARM64 |

조직 runner group 이름은 `credential-provider-trusted`입니다. 각 runner에 `credential-provider-package` 라벨을 추가하고 Git, Python 3.11 이상, Docker와 Buildx를 제공하세요. 이 저장소와 허용된 workflow ref로 그룹 사용을 제한합니다. 공개 저장소에는 Docker 접근이 격리된 일회성 runner를 사용하세요. PR 검증과 게시 권한을 사용하는 attestation·publish job은 GitHub-hosted runner에서 실행합니다. Self-hosted runner는 `main` 및 검증된 태그의 native build와 OS matrix에 사용합니다. [GitHub runner group 설정](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/manage-access)

변수를 켜기 전에 해당 runner가 온라인 상태이고 그룹과 라벨이 일치하는지 확인합니다. runner가 오프라인이면 해당 job은 GitHub 큐에 남습니다. Variables에서 해당 아키텍처를 끄고 다시 실행하면 GitHub-hosted runner를 사용합니다.

## 후보 검증 및 태그 게시

1. 검토한 `main` 커밋에서 Package release workflow를 수동 실행합니다. release candidate artifact의 두 SPDX 문서, 12개 OS·아키텍처 보고서 및 `SHA256SUMS`의 여덟 항목을 확인합니다.
2. lock이 보고하는 publisher 태그를 확인합니다. 현재 후보는 `v1.37.0-2`입니다. 게시할 때 검토한 커밋에서 해당 태그를 만들고 push합니다.
3. Actions에서 단위 테스트, 네 개 패키지, 12개 matrix 결과, attestation 및 공개 자산 검증을 확인합니다.
4. 릴리스의 checksum과 provenance를 확인합니다.

```bash
python3 scripts/validate-inputs.py --tag v1.37.0-2
sha256sum -c SHA256SUMS
gh attestation verify ecr-credential-provider_1.37.0-2_amd64.deb \
  --repo Dotguin/credential-provider-package \
  --signer-workflow Dotguin/credential-provider-package/.github/workflows/release.yml \
  --source-ref refs/tags/v1.37.0-2
```

게시 전에 실패하면 workflow 로그와 draft 자산을 확인합니다. 같은 태그의 draft는 기존 자산의 이름과 SHA-256이 현재 후보와 모두 일치할 때만 재개합니다. 이미 공개한 자산을 바꿔야 하면 revision을 증가시키고 새 태그를 사용합니다.

## 릴리스 산출물

업로드 자산은 RPM·DEB 4개, 아키텍처별 SPDX SBOM 2개, `build-info.json`, `test-report.json`, `SHA256SUMS`로 총 9개입니다. `SHA256SUMS`는 자기 자신을 제외한 8개 파일을 검증합니다. `build-info.json`에는 소스와 패키징 커밋, 빌드 도구와 이미지 digest, 바이너리 및 자산의 SHA-256이 포함됩니다. `test-report.json`은 조립 시점에 고정하며, 이후 attestation·게시·공개 자산 확인 결과는 workflow 로그에 기록합니다.

## 빌드 입력과 패키지 개정 번호

- [lock 파일](../upstream.lock.json)에 공식 upstream 태그, annotated tag object와 peeled commit, 커밋 시각, 정확한 Go 버전, 빌더·테스트 이미지 digest, Syft 배포 파일 SHA-256을 고정합니다. upstream을 갱신할 때 `go.mod`의 최소 Go 버전과 새 태그가 가리키는 커밋을 확인합니다.
- 대응되는 아키텍처의 RPM과 DEB에 같은 정적 ELF를 사용합니다. 패키지는 `ca-certificates`에 의존하며, 운영 설정 파일과 systemd unit은 payload에서 제외합니다. upstream 라이선스 원문과 링크된 Go 모듈 및 Go 런타임 고지를 함께 배포합니다.
- 같은 upstream의 바이너리, 빌드 입력, 패키지 내용 또는 메타데이터가 달라지면 revision을 올립니다. 새 upstream 버전은 revision 1부터 시작합니다. 배포 태그는 `vX.Y.Z-N`, DEB 버전은 `X.Y.Z-N`, RPM Version/Release는 각각 `X.Y.Z`와 `N`입니다.
- 패키지 Maintainer에는 조직 공용 연락처를 사용합니다. [Dotguin 조직 프로필](https://github.com/Dotguin)
