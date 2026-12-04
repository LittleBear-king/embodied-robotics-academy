#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/demo" "$tmp/out"; rmdir "$tmp"' EXIT
cc -std=c11 -Wall -Wextra -Werror -O2 demo.c -o "$tmp/demo"
n=0
while [ "$n" -lt 10 ]; do
    "$tmp/demo" > "$tmp/out"
    diff -u expected.txt "$tmp/out"
    n=$((n+1))
done
cat "$tmp/out"
printf 'repeats=%s\n' "$n"
