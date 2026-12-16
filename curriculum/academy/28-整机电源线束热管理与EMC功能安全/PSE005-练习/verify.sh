#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 loop.py > "$t/normal"
python3 -O loop.py > "$t/optimized"
cmp "$t/normal" "$t/optimized"
cat "$t/normal"
