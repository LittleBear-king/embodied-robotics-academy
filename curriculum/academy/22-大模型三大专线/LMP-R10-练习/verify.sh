#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat >"$tmp/expected" <<'OUT'
valid=yes/yes
no_anchor=yes/unknown
wrong_scope=yes/unknown
content_drift=no/no
local_agree=yes/no
order_drift=yes/no
missing_slot=yes/no
duplicate_slot=no/no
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
