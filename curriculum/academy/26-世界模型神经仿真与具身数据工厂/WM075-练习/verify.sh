#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 -B windows.py > "$a"
python3 -B -O windows.py > "$b"
cmp "$a" "$b"
cat "$a"
