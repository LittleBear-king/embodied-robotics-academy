#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM
python3 -B check.py > "$tmp/ordinary"
python3 -B -O check.py > "$tmp/optimized"
cmp "$tmp/ordinary" "$tmp/optimized"
cat "$tmp/ordinary"
