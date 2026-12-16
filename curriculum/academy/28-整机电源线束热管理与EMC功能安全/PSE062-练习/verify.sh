#!/bin/sh
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
python3 modes.py > "$scratch/a"
python3 -O modes.py > "$scratch/b"
cmp "$scratch/a" "$scratch/b"
cat "$scratch/a"
