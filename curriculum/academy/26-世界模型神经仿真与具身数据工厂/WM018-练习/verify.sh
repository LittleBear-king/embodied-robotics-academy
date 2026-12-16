#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 -B bench.py > "$a"
python3 -B -O bench.py > "$b"
cmp "$a" "$b"
cat "$a"
