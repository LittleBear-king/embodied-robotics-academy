#!/bin/sh
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
sh verify.sh > "$scratch/array"
python3 scalar_match.py > "$scratch/scalar"
python3 -O scalar_match.py > "$scratch/optimized"
cmp "$scratch/scalar" "$scratch/optimized"
cmp "$scratch/array" "$scratch/scalar"
cat "$scratch/scalar"
