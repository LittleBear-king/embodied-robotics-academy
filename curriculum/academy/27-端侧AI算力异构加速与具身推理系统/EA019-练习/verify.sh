#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 cohorts.py > "$plain"
python3 -O cohorts.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
