#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
p="${PYTHON:-python3}"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
"$p" paper_rebin.py > "$tmp/normal"
"$p" -O paper_rebin.py > "$tmp/optimized"
cmp "$tmp/normal" "$tmp/optimized"
cat "$tmp/normal"
