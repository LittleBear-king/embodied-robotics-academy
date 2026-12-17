#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT HUP INT TERM
python3 -B check.py > "$t/normal"
python3 -B -O check.py > "$t/optimized"
cmp "$t/normal" "$t/optimized"
cat "$t/normal"
