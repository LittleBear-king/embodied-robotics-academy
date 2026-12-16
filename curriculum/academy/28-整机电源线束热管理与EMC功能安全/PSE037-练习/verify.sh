#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 cardfix.py > "$a"
python3 -O cardfix.py > "$b"
cmp "$a" "$b"
cat "$a"
