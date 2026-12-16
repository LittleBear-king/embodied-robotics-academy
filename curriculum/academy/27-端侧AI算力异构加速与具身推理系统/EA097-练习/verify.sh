#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 join_acceptance.py >"$work/normal"
python3 -O join_acceptance.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
