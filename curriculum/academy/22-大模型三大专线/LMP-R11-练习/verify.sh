#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat >"$tmp/expected" <<'OUT'
minimum=2
greedy=3
irredundant=4
subset_deletion_loses=yes
full_minus_pair_still=2
duplicate_no_improvement=2
zero_column=-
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
