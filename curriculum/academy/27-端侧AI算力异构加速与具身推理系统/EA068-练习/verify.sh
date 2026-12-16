#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 notice_receipts.py > "$tmp/normal"
python3 -O notice_receipts.py > "$tmp/optimized"
cmp "$tmp/normal" "$tmp/optimized"
cat "$tmp/normal"
