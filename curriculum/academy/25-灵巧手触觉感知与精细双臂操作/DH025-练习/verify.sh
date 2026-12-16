#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
python3 slide_evidence.py > "$t/a"
python3 -O slide_evidence.py > "$t/b"
cmp "$t/a" "$t/b"
cat "$t/a"
