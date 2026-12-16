#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 reproduce_claim.py >"$work/normal"
python3 -O reproduce_claim.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
