#!/bin/sh
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT HUP INT TERM
python3 evidence_notes.py > "$out/normal"
python3 -O evidence_notes.py > "$out/optimized"
cmp "$out/normal" "$out/optimized"
cat "$out/normal"
