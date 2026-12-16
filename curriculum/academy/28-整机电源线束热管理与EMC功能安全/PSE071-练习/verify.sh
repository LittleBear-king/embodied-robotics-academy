#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 rounding.py > "$a"
python3 -O rounding.py > "$b"
cmp "$a" "$b"
cat "$a"
