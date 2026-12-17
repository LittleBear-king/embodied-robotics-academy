#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 -B boxes.py > "$a"
python3 -B -O boxes.py > "$b"
cmp "$a" "$b"
cat "$a"
