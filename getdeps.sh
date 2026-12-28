#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
requirements_file="$repo_root/test-requirements.txt"
state_dir="$repo_root/.deps"
temp_dir="$(mktemp -d "${TMPDIR:-/tmp}/odoo-payroll-deps.XXXXXX")"
trap 'rm -rf -- "$temp_dir"' EXIT

fetch_requirement() {
    local package="$1" repository="$2" ref="$3" module="$4"
    local target="$repo_root/$module" marker="$state_dir/$module.source"
    local legacy_marker="$state_dir/$module.commit"
    local checkout="$temp_dir/$module-source" actual_commit source_marker marker_value

    git init --quiet "$checkout"
    git -C "$checkout" remote add origin "$repository"
    git -C "$checkout" fetch --quiet --depth 1 origin "$ref"
    git -C "$checkout" checkout --quiet --detach FETCH_HEAD
    actual_commit="$(git -C "$checkout" rev-parse HEAD)"
    if [[ ! -f "$checkout/$module/__manifest__.py" ]]; then
        printf 'Requirement %s does not contain addon %s at %s\n' \
            "$package" "$module" "$repository@$ref" >&2
        return 1
    fi

    source_marker="$repository@$ref#subdirectory=$module"$'\n'"$actual_commit"
    if [[ -d "$target" ]]; then
        marker_value=""
        if [[ -f "$marker" ]]; then
            marker_value="$(cat "$marker")"
        elif [[ -f "$legacy_marker" ]]; then
            marker_value="$(cat "$legacy_marker")"
        fi
        if { [[ "$marker_value" == "$source_marker" ]] || [[ "$marker_value" == "$actual_commit" ]]; } \
            && diff -qr -- "$target" "$checkout/$module" >/dev/null 2>&1; then
            if [[ "$marker_value" != "$source_marker" ]]; then
                mkdir -p "$state_dir"
                printf '%s\n' "$source_marker" > "$marker"
                rm -f -- "$legacy_marker"
            fi
            printf '%s is already available from %s at %s\n' \
                "$module" "$repository@$ref" "$actual_commit"
            return 0
        fi
        printf 'Refusing to overwrite existing %s directory: %s\n' "$module" "$target" >&2
        printf 'Remove the directory and its .deps marker only if you want to replace it.\n' >&2
        return 1
    fi
    if [[ -e "$target" ]]; then
        printf 'Refusing to overwrite non-directory path: %s\n' "$target" >&2
        return 1
    fi

    mkdir -p "$state_dir"
    cp -a -- "$checkout/$module" "$target"
    printf '%s\n' "$source_marker" > "$marker"
    printf 'Downloaded %s from %s at %s\n' "$module" "$repository@$ref" "$actual_commit"
}

command -v git >/dev/null 2>&1 || {
    printf '%s\n' 'git is required to download the temporary Odoo addons.' >&2
    exit 127
}
if [[ ! -f "$requirements_file" ]]; then
    printf 'Missing dependency source file: %s\n' "$requirements_file" >&2
    exit 1
fi

requirement_count=0
while IFS= read -r requirement || [[ -n "$requirement" ]]; do
    [[ "$requirement" =~ ^[[:space:]]*$ ]] && continue
    [[ "$requirement" =~ ^[[:space:]]*# ]] && continue
    if [[ ! "$requirement" =~ ^([[:alnum:]_.-]+)[[:space:]]+@[[:space:]]+git\+(https://[^@[:space:]]+)@([^#[:space:]]+)#subdirectory=([[:alnum:]_-]+)$ ]]; then
        printf 'Unsupported dependency line in %s: %s\n' "$requirements_file" "$requirement" >&2
        exit 1
    fi
    package="${BASH_REMATCH[1]}"
    repository="${BASH_REMATCH[2]}"
    ref="${BASH_REMATCH[3]}"
    module="${BASH_REMATCH[4]}"
    fetch_requirement "$package" "$repository" "$ref" "$module"
    ((requirement_count += 1))
done < "$requirements_file"

if (( requirement_count == 0 )); then
    printf 'No addon dependencies found in %s\n' "$requirements_file" >&2
    exit 1
fi

printf 'Temporary addons are available in the repository root; resolved commits are recorded in %s\n' \
    "$state_dir"
