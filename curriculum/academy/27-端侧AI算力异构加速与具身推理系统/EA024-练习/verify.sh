#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 baseline.py > "$plain"
python3 -O baseline.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
