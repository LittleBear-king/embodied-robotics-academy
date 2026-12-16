#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 -B epochs.py > "$a"
python3 -B -O epochs.py > "$b"
cmp "$a" "$b"
cat "$a"
