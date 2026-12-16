#!/bin/sh
set -eu
cd "$(dirname "$0")"
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
python3 audit.py > "$temp/normal"
python3 -O audit.py > "$temp/optimized"
cmp "$temp/normal" "$temp/optimized"
cat "$temp/normal"
