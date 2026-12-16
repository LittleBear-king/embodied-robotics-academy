#!/bin/sh
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 lab.py > "$t/py"
python3 -O lab.py > "$t/pyo"
for mode in 0 2; do
    c++ -std=c++17 -Wall -Wextra -Werror "-O$mode" -DNDEBUG lab.cpp -o "$t/bin"
    "$t/bin" > "$t/cpp$mode"
    cmp "$t/py" "$t/cpp$mode"
done
cmp "$t/py" "$t/pyo"
cat "$t/py"
