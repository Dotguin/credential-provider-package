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
2. lock이 보고하는 publisher 태그를 확인합니다. 최초 후보는 `v1.37.0-1`입니다. 게시할 때 검토한 커밋에서 해당 태그를 만들고 push합니다.
3. Actions에서 단위 테스트, 네 개 패키지, 12개 matrix 결과, attestation 및 공개 자산 검증을 확인합니다.
4. 릴리스의 checksum과 provenance를 확인합니다.

```bash
python3 scripts/validate-inputs.py --tag v1.37.0-1
sha256sum -c SHA256SUMS
gh attestation verify ecr-credential-provider_1.37.0-1_amd64.deb \
  --repo Dotguin/credential-provider-package \
  --signer-workflow Dotguin/credential-provider-package/.github/workflows/release.yml \
  --source-ref refs/tags/v1.37.0-1
```

게시 전에 실패하면 workflow 로그와 draft 자산을 확인합니다. 같은 태그의 draft는 기존 자산의 이름과 SHA-256이 현재 후보와 모두 일치할 때만 재개합니다. 이미 공개한 자산을 바꿔야 하면 revision을 증가시키고 새 태그를 사용합니다.

## 변경할 입력

Upstream 태그와 peeled commit, source timestamp, Go patch 및 builder digest는 `upstream.lock.json`에 함께 반영합니다. 대상 OS 이미지와 Syft 공식 배포 파일 SHA-256도 고정합니다. 같은 upstream 버전의 바이너리, 빌드 입력 또는 패키지 payload를 바꿀 때는 package revision을 올립니다. 패키지 Maintainer에는 조직 공용 연락처를 사용합니다. [Dotguin 조직 프로필](https://github.com/Dotguin)
