# AWS ECR Credential Provider

이 패키지는 Kubernetes AWS ECR Credential Provider를 빌드한 Dotguin의 비공식 패키지입니다. 설치된 바이너리는 `/opt/credential-provider/bin/ecr-credential-provider`에 있습니다.

기존 kubelet 설정 파일이 있으면 이 디렉터리의 `credential-provider.yaml.example`에 있는 Provider 항목을 검토해 병합합니다. 새 설정에는 예제 파일을 `/opt/credential-provider/config/credential-provider.yaml`로 복사하고 노드의 권한 정책에 맞게 설정합니다. 기존 파일을 덮어쓰지 않도록 `cp -n`을 사용할 수 있습니다.

kubelet이 설정 파일을 읽도록 노드의 kubelet 시작 인자에 아래 두 값을 적용합니다.

```text
--image-credential-provider-bin-dir=/opt/credential-provider/bin
--image-credential-provider-config=/opt/credential-provider/config/credential-provider.yaml
```

설정의 `apiVersion`은 kubelet 설정 형식이며 Provider 항목의 `apiVersion`은 실행 파일의 요청·응답 API입니다. Provider의 `name`은 바이너리 이름과 일치해야 합니다. `defaultCacheDuration`은 Provider가 응답에 cache duration을 지정하지 않았을 때 사용합니다.

Provider는 AWS SDK 기본 자격 증명 체인을 사용합니다. 노드의 AWS identity에 ECR 이미지 다운로드 권한을 부여하고 노드 운영 절차에 따라 kubelet을 재시작합니다. 검증할 때는 kubelet을 통해 private ECR 이미지가 실제로 pull되는지 확인합니다.

제거 후에도 직접 만든 설정과 다른 Provider의 파일은 보존됩니다. 설치 가능 대상과 실제 kubelet/ECR 연동 검증 내역은 저장소의 호환성 문서를 확인하세요.

- [패키지 및 호환성 문서](https://github.com/Dotguin/credential-provider-package)
- [Kubernetes kubelet credential provider 문서](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-credential-provider/)
