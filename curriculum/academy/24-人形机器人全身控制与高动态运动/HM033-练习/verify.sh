#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
p="${PYTHON:-python3}"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
"$p" layers.py > "$tmp/normal"
"$p" -O layers.py > "$tmp/optimized"
cmp "$tmp/normal" "$tmp/optimized"
cat "$tmp/normal"
