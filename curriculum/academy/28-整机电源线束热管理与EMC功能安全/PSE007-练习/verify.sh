#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 peaks.py > "$t/normal"
python3 -O peaks.py > "$t/optimized"
cmp "$t/normal" "$t/optimized"
cat "$t/normal"
