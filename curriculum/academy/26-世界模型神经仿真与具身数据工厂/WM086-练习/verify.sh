#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 -B trace.py > "$a"
python3 -B -O trace.py > "$b"
cmp "$a" "$b"
cat "$a"
