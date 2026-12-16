#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 input_cards.py > "$plain"
python3 -O input_cards.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
