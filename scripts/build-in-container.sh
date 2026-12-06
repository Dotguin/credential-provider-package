#!/usr/bin/env bash
set -euo pipefail

version=$1 arch=$2 tag=$3
[[ $(go env GOVERSION) == "$version" ]]
native=$(go env GOHOSTARCH)
mkdir -p /artifacts/upstream-licenses
go test -mod=readonly -count=1 -json ./cmd/ecr-credential-provider > /artifacts/upstream-unit.jsonl ||
    { cat /artifacts/upstream-unit.jsonl >&2; exit 1; }
binary=/artifacts/ecr-credential-provider
GOOS=linux GOARCH="$arch" GOAMD64=v1 GOARM64=v8.0 \
    go build -mod=readonly -trimpath -buildvcs=false \
    -ldflags="-s -w -X main.gitVersion=$tag" -o "$binary" ./cmd/ecr-credential-provider
readelf -h -l -d "$binary" > /artifacts/elf.txt
if grep -Eq '\b(INTERP|NEEDED)\b' /artifacts/elf.txt; then
    echo "Provider has a dynamic dependency" >&2
    exit 1
fi
go version -m "$binary" > /artifacts/go-build-info.txt
if [[ $arch == "$native" ]]; then
    bash /scripts/smoke.sh "$binary" "$tag"
    printf 'pass\n' > /artifacts/smoke-status
else
    printf 'not-run\n' > /artifacts/smoke-status
fi
printf '%s\n' "$native" > /artifacts/native-arch
install -m 0644 LICENSE NOTICE THIRD-PARTY-LICENSES /artifacts/upstream-licenses/
bash /scripts/bundled-licenses.sh /artifacts/go-build-info.txt \
    > /artifacts/upstream-licenses/BUNDLED-LICENSES
cmp go.mod /tmp/go.mod
cmp go.sum /tmp/go.sum
