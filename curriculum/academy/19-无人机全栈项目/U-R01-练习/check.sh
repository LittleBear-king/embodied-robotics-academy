#!/bin/sh
set -eu
cd "$(dirname "$0")"
export LC_ALL=C
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
python3 audit.py < cases.tsv > "$t/py"
python3 -O audit.py < cases.tsv > "$t/pyo"
c++ -std=c++17 -Wall -Wextra -Werror -O0 audit.cpp -o "$t/c0"
c++ -std=c++17 -Wall -Wextra -Werror -O2 -DNDEBUG audit.cpp -o "$t/c2"
"$t/c0" < cases.tsv > "$t/o0"
"$t/c2" < cases.tsv > "$t/o2"
for o in py pyo o0 o2; do cmp expected.txt "$t/$o"; done
cat "$t/py"
