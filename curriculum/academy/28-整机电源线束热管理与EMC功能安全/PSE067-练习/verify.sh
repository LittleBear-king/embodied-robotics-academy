#!/bin/sh
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
python3 matched.py > "$scratch/normal"
python3 -O matched.py > "$scratch/optimized"
cmp "$scratch/normal" "$scratch/optimized"
cat "$scratch/normal"
