#!/usr/bin/env bash
set -euo pipefail

binary=$1 tag=$2
work=$(mktemp -d)
trap 'rm -r -- "$work"' EXIT

run() {
    timeout --kill-after=1s 9s env -i HOME="$work" AWS_EC2_METADATA_DISABLED=true \
        AWS_CONFIG_FILE="$work/config" AWS_SHARED_CREDENTIALS_FILE="$work/credentials" "$binary" "$@"
}

version=$(run --version </dev/null)
[[ $version == "ecr-credential-provider version $tag" ]]

expect_error() {
    local request=$1 message=$2 status=0
    run < <(printf '%s' "$request") >"$work/stdout" 2>"$work/stderr" || status=$?
    if (( status == 0 || status >= 124 )) || [[ -s $work/stdout ]] ||
        ! grep -Eiq "$message" "$work/stderr"; then
        printf 'Smoke check failed: %s (exit %s)\n' "$message" "$status" >&2
        cat "$work/stdout" "$work/stderr" >&2
        return 1
    fi
}

expect_error '{' 'json|parsing|unexpected end'
expect_error '{"apiVersion":"credentialprovider.kubelet.k8s.io/v2","kind":"CredentialProviderRequest"}' 'group version'
expect_error '{"apiVersion":"credentialprovider.kubelet.k8s.io/v1","kind":"Other"}' 'kind'
expect_error '{"apiVersion":"credentialprovider.kubelet.k8s.io/v1","kind":"CredentialProviderRequest","image":""}' 'image in plugin request was empty'
