#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 play.py > "$t/a"
python3 -O play.py > "$t/b"
cmp "$t/a" "$t/b"
cat "$t/a"
