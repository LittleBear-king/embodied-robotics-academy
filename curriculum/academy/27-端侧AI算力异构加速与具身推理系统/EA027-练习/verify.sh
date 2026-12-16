#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 batch_paper.py > "$plain"
python3 -O batch_paper.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
