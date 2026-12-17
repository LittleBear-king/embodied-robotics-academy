#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT HUP INT TERM
python3 -B check.py >"$a"
python3 -B -O check.py >"$b"
cmp "$a" "$b"
cat "$a"
