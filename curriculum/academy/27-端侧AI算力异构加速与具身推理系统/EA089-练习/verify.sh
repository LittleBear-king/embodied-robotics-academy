#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 paper_choices.py >"$work/normal"
python3 -O paper_choices.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
