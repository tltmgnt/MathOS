#!/usr/bin/env bash
# Match the archive expected by Mathlib v4.14.0 on GitHub's Linux x64 runners.
set -euo pipefail
asset=leantar-v0.1.14-x86_64-unknown-linux-musl
url="https://github.com/digama0/leangz/releases/download/v0.1.14/$asset.tar.gz"
digest=d27d6e2e54574cacd426e5dcad8d4c41368b69165d40f56c4be6b185ef4b4611
stage=$(mktemp -d "${RUNNER_TEMP:?}/leantar.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
for attempt in 1 2 3 4; do
    if curl --fail --location --silent --show-error --max-time 90 "$url" -o "$stage/archive" &&
        echo "$digest  $stage/archive" | sha256sum --check --status; then
        tar xzf "$stage/archive" -C "$stage" "$asset/leantar"
        cache_dir="${XDG_CACHE_HOME:-$HOME/.cache}/mathlib"
        mkdir -p "$cache_dir"
        install -m 755 "$stage/$asset/leantar" "$cache_dir/leantar-0.1.14"
        "$cache_dir/leantar-0.1.14" --version
        exit 0
    fi
    echo "leantar download or checksum failed on attempt $attempt" >&2
    sleep "$((attempt * 2))"
done
exit 1
