#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 ledger.py > "$a"
python3 -O ledger.py > "$b"
cmp "$a" "$b"
cat "$a"
