#!/usr/bin/env bash
set -euo pipefail

[[ $# == 1 && $GITHUB_EVENT_NAME == push && $GITHUB_REF == "refs/tags/$GITHUB_REF_NAME" ]]
[[ $GITHUB_REPOSITORY == Dotguin/credential-provider-package ]]
assets=$(cd -- "$1" && pwd)
tag=$GITHUB_REF_NAME
repo=$GITHUB_REPOSITORY
python3 scripts/validate-inputs.py --tag "$tag" >/dev/null
commit=$(git rev-parse "$GITHUB_SHA^{commit}")
[[ $(git rev-parse HEAD) == "$commit" ]]
[[ $(jq -r .packaging_commit "$assets/build-info.json") == "$commit" ]]
[[ $(jq -r .publisher_tag "$assets/build-info.json") == "$tag" ]]
(cd "$assets" && sha256sum --check --strict SHA256SUMS)
mapfile -t files < <(find "$assets" -mindepth 1 -maxdepth 1 -type f -print | sort)
[[ ${#files[@]} == 9 && $(find "$assets" -mindepth 1 -maxdepth 1 | wc -l) == 9 ]]

verify_remote_tag() {
    local name="refs/tags/$tag" remote_commit
    remote_commit=$(git ls-remote --exit-code origin "$name" "$name^{}" |
        awk -v ref="$name" '$2 == ref { tag = $1 } $2 == ref "^{}" { peeled = $1 }
            END { print (peeled ? peeled : tag) }')
    if [[ $remote_commit != "$commit" ]]; then
        echo "Publisher tag has changed since the workflow started: $tag" >&2
        exit 1
    fi
}

verify_remote_tag
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT
releases() {
    gh api --paginate "repos/$repo/releases?per_page=100" |
        jq -s --arg tag "$tag" '[.[][] | select(.tag_name == $tag)]'
}
merge_status=$(releases)
count=$(jq length <<< "$merge_status")
[[ $count -le 1 ]]
if [[ $count == 0 ]]; then
    gh release create "$tag" --repo "$repo" --verify-tag --draft --latest=false \
        --title "AWS ECR Credential Provider $tag" --notes-file - <<'NOTES'
This release contains native AMD64 and ARM64 RPM and DEB packages. The matrix in
`test-report.json` covers package installation, lifecycle and offline protocol smoke checks.
Kubelet and private ECR pull integration requires a live node and is recorded separately.

Download the release files and run `sha256sum -c SHA256SUMS`.
Verify provenance with `gh attestation verify FILE --repo Dotguin/credential-provider-package`.
NOTES
    merge_status=$(releases)
fi
id=$(jq -er 'if length == 1 and .[0].draft then .[0].id else error("release must be a unique draft") end' <<< "$merge_status")
gh api --paginate "repos/$repo/releases/$id/assets?per_page=100" | jq -s 'add // []' > "$work/existing.json"

python3 - "$assets" "$work/existing.json" "$work/missing" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

directory, existing, missing = map(Path, sys.argv[1:])
expected = {path.name: path for path in directory.iterdir()}
seen = set()
for entry in json.loads(existing.read_text()):
    name = entry["name"]
    if name in seen or name not in expected or entry["state"] != "uploaded":
        sys.exit(f"draft has an unexpected, duplicate or incomplete asset: {name}")
    with expected[name].open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if entry["digest"] != "sha256:" + digest:
        sys.exit(f"draft asset has a different SHA-256: {name}")
    seen.add(name)
missing.write_text("".join(name + "\n" for name in sorted(expected.keys() - seen)))
PY

while IFS= read -r name; do
    gh release upload "$tag" --repo "$repo" "$assets/$name"
done < "$work/missing"

verify_download() {
    local directory=$1
    mkdir "$directory"
    gh release download "$tag" --repo "$repo" --pattern '*' --dir "$directory"
    diff -qr "$assets" "$directory"
    (cd "$directory" && sha256sum --check --strict SHA256SUMS)
}

verify_download "$work/draft"
verify_remote_tag
gh release edit "$tag" --repo "$repo" --draft=false --latest=false
verify_download "$work/public"

for asset in "$work"/public/*; do
    gh attestation verify "$asset" --repo "$repo" \
        --signer-workflow "$repo/.github/workflows/release.yml" --source-ref "$GITHUB_REF"
done
printf 'Verified all nine publicly downloadable assets and attestations.\n' >> "$GITHUB_STEP_SUMMARY"
