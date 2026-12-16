#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat >"$tmp/expected" <<'OUT'
even=3,4,5
odd=6
impossible=-
zero=0,1
pool=9,10,11
narrow=11
bad_total=-
unit_equivalent=yes
unsafe_rejected=yes
OUT
python3 check.py >"$tmp/p"
diff -u "$tmp/expected" "$tmp/p"
python3 -O check.py >"$tmp/po"
cmp "$tmp/p" "$tmp/po"
for opt in 0 2; do
  c++ -std=c++17 -Wall -Wextra -Werror -pedantic -O"$opt" check.cpp -o "$tmp/c"
  "$tmp/c" >"$tmp/c$opt"
  cmp "$tmp/p" "$tmp/c$opt"
done
cat "$tmp/p"
