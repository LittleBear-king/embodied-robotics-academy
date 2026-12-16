#!/bin/sh
set -eu
cd "$(dirname "$0")"
a=$(mktemp)
b=$(mktemp)
trap 'rm -f "$a" "$b"' EXIT
OPENBLAS_NUM_THREADS=1 python3 envelope.py > "$a"
OPENBLAS_NUM_THREADS=1 python3 -O envelope.py > "$b"
cmp "$a" "$b"
cat "$a"
