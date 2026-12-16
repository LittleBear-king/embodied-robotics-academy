#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 branch_audit.py > "$plain"
python3 -O branch_audit.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
