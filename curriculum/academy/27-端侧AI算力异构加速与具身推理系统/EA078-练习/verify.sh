#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT HUP INT TERM
python3 paper_signature.py > "$out/normal"
python3 -O paper_signature.py > "$out/optimized"
cmp "$out/normal" "$out/optimized"
cat "$out/normal"
