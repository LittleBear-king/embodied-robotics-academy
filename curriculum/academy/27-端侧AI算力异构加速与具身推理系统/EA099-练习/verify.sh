#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 paper_duck_counts.py >"$work/normal"
python3 -O paper_duck_counts.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
