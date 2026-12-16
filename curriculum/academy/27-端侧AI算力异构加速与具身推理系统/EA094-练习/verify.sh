#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 split_factors.py >"$work/normal"
python3 -O split_factors.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
