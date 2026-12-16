#!/bin/sh
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
python3 topology.py > "$scratch/a"
python3 -O topology.py > "$scratch/b"
cmp "$scratch/a" "$scratch/b"
cat "$scratch/a"
