#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 metric_denominators.py >"$work/normal"
python3 -O metric_denominators.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
