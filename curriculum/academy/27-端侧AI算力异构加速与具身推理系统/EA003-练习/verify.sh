#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 graph_cost.py > "$tmp/plain"
python3 -O graph_cost.py > "$tmp/optimized"
cmp "$tmp/plain" "$tmp/optimized"
cat "$tmp/plain"
