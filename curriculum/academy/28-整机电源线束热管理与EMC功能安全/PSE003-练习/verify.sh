#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 readpoint.py > "$t/normal"
python3 -O readpoint.py > "$t/optimized"
cmp "$t/normal" "$t/optimized"
cat "$t/normal"
