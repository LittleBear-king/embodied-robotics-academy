#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 compact.py > "$plain"
python3 -O compact.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
