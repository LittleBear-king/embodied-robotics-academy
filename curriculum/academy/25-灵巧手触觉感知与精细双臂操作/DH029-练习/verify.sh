#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 clipped_scores.py > "$t/a"
python3 -O clipped_scores.py > "$t/b"
cmp "$t/a" "$t/b"
cat "$t/a"
