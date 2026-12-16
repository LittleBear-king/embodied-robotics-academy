#!/bin/sh
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
python3 lab.py > "$d/py"
python3 -O lab.py > "$d/pyo"
for opt in 0 2; do
    c++ -std=c++17 -Wall -Wextra -Werror -O"$opt" lab.cpp -o "$d/lab"
    "$d/lab" > "$d/cpp$opt"
    cmp "$d/py" "$d/cpp$opt"
done
cmp "$d/py" "$d/pyo"
cat "$d/py"
