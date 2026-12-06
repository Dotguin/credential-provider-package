#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

printf 'Go runtime and standard library (%s)\n\n' "$(go env GOVERSION)"
cat "$(go env GOROOT)/LICENSE" "$(go env GOROOT)/PATENTS"

# Build info enumerates the modules linked into this binary.
if grep -Eq '^[[:space:]]*=>' "$1"; then
    echo "Module replacements require a license review" >&2
    exit 1
fi
while read -r module version; do
    directory=$(go list -mod=readonly -m -f '{{.Dir}}' "$module")
    [[ -n $directory && -d $directory ]]
    printf '\n\n===== %s %s =====\n' "$module" "$version"
    found=0
    for notice in "$directory"/{LICENSE*,LICENCE*,COPYING*,NOTICE*,PATENTS*}; do
        [[ -f $notice ]] || continue
        printf '\n--- %s ---\n\n' "${notice##*/}"
        cat -- "$notice"
        case ${notice##*/} in LICENSE*|LICENCE*|COPYING*) found=1 ;; esac
    done
    if [[ $found != 1 ]]; then
        echo "Missing license text for $module $version" >&2
        exit 1
    fi
done < <(awk '$1 == "dep" {print $2, $3}' "$1" | LC_ALL=C sort)
