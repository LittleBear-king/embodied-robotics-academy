#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 paper_material.py > "$t/a"
python3 -O paper_material.py > "$t/b"
cmp "$t/a" "$t/b"
cat "$t/a"
