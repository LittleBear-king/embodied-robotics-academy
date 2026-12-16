#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 steps.py > "$a"
python3 -O steps.py > "$b"
cmp "$a" "$b"
cat "$a"
