#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 gaps.py > "$t/a"
python3 -O gaps.py > "$t/b"
cmp "$t/a" "$t/b"
cat "$t/a"
