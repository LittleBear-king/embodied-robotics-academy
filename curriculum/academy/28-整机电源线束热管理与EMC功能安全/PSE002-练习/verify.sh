#!/bin/sh
set -eu
cd "$(dirname "$0")"
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
python3 budget.py > "$temp/normal"
python3 -O budget.py > "$temp/optimized"
cmp "$temp/normal" "$temp/optimized"
cat "$temp/normal"
