#!/bin/sh
set -eu
cd "$(dirname "$0")"
plain=$(mktemp)
optimized=$(mktemp)
trap 'rm -f "$plain" "$optimized"' EXIT
python3 transfer_ledger.py > "$plain"
python3 -O transfer_ledger.py > "$optimized"
cmp "$plain" "$optimized"
cat "$plain"
