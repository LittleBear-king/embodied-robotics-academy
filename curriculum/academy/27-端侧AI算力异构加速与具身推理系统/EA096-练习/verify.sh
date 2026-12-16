#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 review_paper_scope.py >"$work/normal"
python3 -O review_paper_scope.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
