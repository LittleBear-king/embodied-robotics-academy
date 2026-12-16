#!/bin/sh
set -eu
cd "$(dirname "$0")"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT HUP INT TERM
python3 check.py >"$d/py"
python3 -O check.py >"$d/py-o"
c++ -std=c++17 -Wall -Wextra -Werror -O0 check.cpp -o "$d/cpp"
c++ -std=c++17 -Wall -Wextra -Werror -O2 -DNDEBUG check.cpp -o "$d/cpp-o"
"$d/cpp" >"$d/out"
"$d/cpp-o" >"$d/out-o"
cmp "$d/py" "$d/py-o"
cmp "$d/py" "$d/out"
cmp "$d/py" "$d/out-o"
cat "$d/py"
