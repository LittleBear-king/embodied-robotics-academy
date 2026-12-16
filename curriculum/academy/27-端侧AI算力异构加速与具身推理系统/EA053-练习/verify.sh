#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 cold_accounting.py > "$tmp/plain"
python3 -O cold_accounting.py > "$tmp/optimized"
cmp "$tmp/plain" "$tmp/optimized"
cat "$tmp/plain"
