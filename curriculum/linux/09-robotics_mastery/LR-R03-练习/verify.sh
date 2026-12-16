#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
python3 model.py > "$tmp/py"
python3 -O model.py > "$tmp/pyO"
c++ -Wall -Wextra -Werror -std=c++17 -O0 model.cpp -o "$tmp/c0"
c++ -Wall -Wextra -Werror -std=c++17 -O2 model.cpp -o "$tmp/c2"
"$tmp/c0" > "$tmp/c0.txt"
"$tmp/c2" > "$tmp/c2.txt"
cmp "$tmp/py" "$tmp/pyO"
cmp "$tmp/py" "$tmp/c0.txt"
cmp "$tmp/py" "$tmp/c2.txt"
cat "$tmp/py"
