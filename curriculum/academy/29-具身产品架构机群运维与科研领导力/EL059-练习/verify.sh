#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 factorial.py > "$tmp/a"
python3 -O factorial.py > "$tmp/b"
cmp "$tmp/a" "$tmp/b"
cat "$tmp/a"
