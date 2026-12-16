#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 rank.py >"$tmp/py"
python3 -O rank.py >"$tmp/pyO"
c++ -std=c++17 -Wall -Wextra -Werror -O0 rank.cpp -o "$tmp/cxx"
c++ -std=c++17 -Wall -Wextra -Werror -O2 -DNDEBUG rank.cpp -o "$tmp/cxxO"
"$tmp/cxx" >"$tmp/cxx.txt"
"$tmp/cxxO" >"$tmp/cxxO.txt"
for v in pyO cxx.txt cxxO.txt; do cmp "$tmp/py" "$tmp/$v"; done
cat "$tmp/py"
