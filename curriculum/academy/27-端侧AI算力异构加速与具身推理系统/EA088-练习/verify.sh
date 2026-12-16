#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 transfer_rules.py >"$work/normal"
python3 -O transfer_rules.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
