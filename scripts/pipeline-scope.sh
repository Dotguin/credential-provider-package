#!/usr/bin/env bash
set -euo pipefail
trusted=false docs_only=false

if [[ $GITHUB_REF == refs/tags/* && $GITHUB_EVENT_NAME == push ]]; then
    python3 scripts/validate-inputs.py --tag "$GITHUB_REF_NAME"
    git merge-base --is-ancestor "$(git rev-parse "$GITHUB_SHA^{commit}")" refs/remotes/origin/main
    trusted=true
elif [[ $GITHUB_REF == refs/heads/main && $GITHUB_EVENT_NAME != pull_request ]]; then
    trusted=true
fi
if [[ $ALLOW_DOCS_ONLY == true && -n $BEFORE_SHA ]] && git cat-file -e "$BEFORE_SHA^{commit}" 2>/dev/null; then
    git diff --name-only --no-renames -z "$BEFORE_SHA" "$GITHUB_SHA" > "$RUNNER_TEMP/credential-provider-changes"
    docs_only=true
    while IFS= read -r -d '' path; do
        case $path in
            docs/*.md|README.md|SECURITY.md) ;;
            *) docs_only=false; break ;;
        esac
    done < "$RUNNER_TEMP/credential-provider-changes"
fi

# Every tracked local Markdown link in the documentation must resolve.
python3 scripts/check-doc-links.py
printf 'trusted=%s\ndocs-only=%s\n' "$trusted" "$docs_only" >> "$GITHUB_OUTPUT"
