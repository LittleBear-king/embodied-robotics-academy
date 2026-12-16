#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 check.py > "$tmp/regular"
python3 -O check.py > "$tmp/optimized"
cmp "$tmp/regular" "$tmp/optimized"
cat "$tmp/regular"
