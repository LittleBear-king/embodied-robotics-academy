#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 boundary.py > "$t/normal"
python3 -O boundary.py > "$t/optimized"
cmp "$t/normal" "$t/optimized"
cat "$t/normal"
