#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 output_cards.py > "$plain"
python3 -O output_cards.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
