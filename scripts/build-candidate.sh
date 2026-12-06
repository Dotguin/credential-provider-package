#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
arch=$1 output=$2
case $arch in
    amd64) expected=x86_64 ;;
    arm64) expected=aarch64 ;;
    *) echo "Unsupported architecture: $arch" >&2; exit 2 ;;
esac
[[ $(uname -m) == "$expected" && $(docker info --format '{{.Architecture}}') == "$expected" ]] ||
    { echo "A native $arch runner and daemon are required" >&2; exit 1; }
build=$output/build/linux-$arch
"$root/build.sh" --arch "$arch" --output "$output"
for fmt in deb rpm; do
    "$root/build-$fmt.sh" --input "$build" --output "$output/packages"
    "$root/build-$fmt.sh" --input "$build" --output "$output/fixtures" --test-upgrade
done
"$root/scripts/generate-sbom.sh" --input "$build" --output "$output/sbom"
