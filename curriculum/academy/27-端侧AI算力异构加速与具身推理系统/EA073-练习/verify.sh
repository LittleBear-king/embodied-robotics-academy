#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT HUP INT TERM
python3 delay_bins.py > "$out/normal"
python3 -O delay_bins.py > "$out/optimized"
cmp "$out/normal" "$out/optimized"
cat "$out/normal"
