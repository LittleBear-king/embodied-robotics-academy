#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 paper_slots.py > "$plain"
python3 -O paper_slots.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
