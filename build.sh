#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
lock=$root/upstream.lock.json arch=all output=output
usage() {
    echo "Usage: $0 [--lock FILE] [--arch amd64|arm64|all] [--output DIRECTORY]"
}
while (( $# )); do
    case $1 in
        --help) usage; exit ;;
        --lock|--arch|--output)
            [[ $# -ge 2 && -n $2 && $2 != --* ]] || { usage >&2; exit 2; }
            case $1 in
                --lock) lock=$2 ;;
                --arch) arch=$2 ;;
                --output) output=$2 ;;
            esac
            shift 2 ;;
        *) usage >&2; exit 2 ;;
    esac
done
case $arch in
    all) arches=(amd64 arm64) ;;
    amd64|arm64) arches=("$arch") ;;
    *) usage >&2; exit 2 ;;
esac

"$root/scripts/validate-inputs.py" --lock "$lock" >/dev/null
commit=$(git -C "$root" rev-parse HEAD)
dirty=false
if [[ -n $(git -C "$root" status --porcelain --untracked-files=normal) ]]; then dirty=true; fi
mkdir -p -- "$output/build"
output=$(cd -- "$output/build" && pwd)
for target in "${arches[@]}"; do
    if [[ -e $output/linux-$target || -L $output/linux-$target ]]; then
        echo "Output already exists: $output/linux-$target" >&2
        exit 2
    fi
done
work=$(mktemp -d "$output/.build.XXXXXX")
trap 'rm -r -- "$work"' EXIT
cp -- "$lock" "$work/upstream.lock.json"
"$root/scripts/resolve-source.sh" "$work/upstream.lock.json" "$work/checkout"
mkdir "$work/source"
git -C "$work/checkout" archive HEAD | tar -x -C "$work/source"
mapfile -t fields < <(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["toolchain"]["image"],d["toolchain"]["go_version"],d["upstream"]["tag"],sep="\n")' "$work/upstream.lock.json")

case $(uname -m) in
    x86_64) native=amd64 ;;
    aarch64) native=arm64 ;;
    *) echo "Unsupported build host architecture" >&2; exit 2 ;;
esac
for target in "${arches[@]}"; do
    destination=$work/linux-$target
    docker buildx build --platform "linux/$native" --file "$root/Dockerfile-build" \
        --build-context "upstream=$work/source" --output "type=local,dest=$destination" \
        --build-arg "GO_IMAGE=${fields[0]}" --build-arg "GO_VERSION=${fields[1]}" \
        --build-arg "UPSTREAM_TAG=${fields[2]}" --build-arg "PROVIDER_ARCH=$target" "$root"
    cp -- "$work/upstream.lock.json" "$destination/"
    python3 "$root/scripts/build-manifest.py" "$destination" "$target" "$commit" "$dirty"
done
for target in "${arches[@]}"; do
    mv -T -n -- "$work/linux-$target" "$output/linux-$target"
    if [[ -e $work/linux-$target ]]; then
        echo "Concurrent build populated $output/linux-$target" >&2
        exit 1
    fi
done
