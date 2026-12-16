#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
python3 source_audit.py > "$a"
python3 -O source_audit.py > "$b"
cmp "$a" "$b"
cat "$a"
