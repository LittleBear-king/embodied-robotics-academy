#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 balanced_conditions.py >"$work/normal"
python3 -O balanced_conditions.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
