#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
p="${PYTHON:-python3}"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
"$p" linearize.py > "$tmp/normal"
"$p" -O linearize.py > "$tmp/optimized"
cmp "$tmp/normal" "$tmp/optimized"
cat "$tmp/normal"
