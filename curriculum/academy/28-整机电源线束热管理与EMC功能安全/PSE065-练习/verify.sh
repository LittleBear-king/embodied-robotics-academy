#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
python3 evidence.py > "$tmp/normal"
python3 -O evidence.py > "$tmp/optimized"
cmp "$tmp/normal" "$tmp/optimized"
cat "$tmp/normal"
