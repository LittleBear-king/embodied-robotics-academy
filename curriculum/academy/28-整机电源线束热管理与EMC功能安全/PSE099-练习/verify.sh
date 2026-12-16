#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 slots.py > "$a"
python3 -O slots.py > "$b"
cmp "$a" "$b"
cat "$a"
