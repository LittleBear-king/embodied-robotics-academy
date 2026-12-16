#!/bin/sh
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
python3 density.py > "$d/a"
python3 -O density.py > "$d/b"
for opt in 0 2; do
    c++ -std=c++17 -Wall -Wextra -Werror -O"$opt" -DNDEBUG density.cpp -o "$d/bin"
    "$d/bin" > "$d/c$opt"
    cmp "$d/a" "$d/c$opt"
done
cmp "$d/a" "$d/b"
cat "$d/a"
