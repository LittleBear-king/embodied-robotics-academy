#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 count_same_task.py >"$work/normal"
python3 -O count_same_task.py >"$work/optimized"
cmp "$work/normal" "$work/optimized"
cat "$work/normal"
