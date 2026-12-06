#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $# != 2 || -e $2 ]]; then
    echo "Usage: $0 LOCK NEW_CHECKOUT_DIRECTORY" >&2
    exit 2
fi
lock=$1 destination=$2
"$root/scripts/validate-inputs.py" --lock "$lock" >/dev/null
mapfile -t fields < <(python3 -c 'import json,sys; s=json.load(open(sys.argv[1]))["upstream"]; print(s["repository"],s["tag"],s["tag_object"],s["commit"],s["source_date_epoch"],sep="\n")' "$lock")
repository=${fields[0]} tag=${fields[1]} tag_object=${fields[2]} commit=${fields[3]} epoch=${fields[4]}

# Fetch the exact ref into a new repository without using caller Git configuration.
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
git init --quiet --template= -- "$destination"
git -C "$destination" fetch --quiet --depth=1 --no-tags "$repository" "refs/tags/$tag:refs/tags/$tag"
[[ $(git -C "$destination" rev-parse "refs/tags/$tag") == "$tag_object" ]] ||
    { echo "Upstream tag object mismatch: $tag" >&2; exit 1; }
[[ $(git -C "$destination" rev-parse "refs/tags/$tag^{commit}") == "$commit" ]] ||
    { echo "Upstream commit mismatch: $tag" >&2; exit 1; }
[[ $(git -C "$destination" show -s --format=%ct "$commit") == "$epoch" ]] ||
    { echo "Upstream commit timestamp mismatch: $tag" >&2; exit 1; }
git -C "$destination" checkout --quiet --detach "$commit"
