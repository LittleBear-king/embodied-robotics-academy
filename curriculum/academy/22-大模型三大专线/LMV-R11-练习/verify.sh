#!/bin/sh
set -eu
cd "$(dirname "$0")"
p=$(mktemp -d)
trap 'rm -rf "$p"' EXIT
python3 cells.py > "$p/py"
python3 -O cells.py > "$p/py-O"
cmp "$p/py" "$p/py-O"
for opt in 0 2; do
  c++ -std=c++17 -Wall -Wextra -Werror -O"$opt" cells.cpp -o "$p/cpp"
  "$p/cpp" > "$p/cpp-out"
  cmp "$p/py" "$p/cpp-out"
  for mode in repeat dedup_text input_order; do
    if "$p/cpp" "$mode" > "$p/log" 2> "$p/err"; then exit 1; fi
    grep -q '^vector ' "$p/err"
  done
done
for mode in repeat dedup_text input_order; do
  if python3 cells.py "$mode" > "$p/log" 2> "$p/err"; then exit 1; fi
  grep -q 'ValueError: vector ' "$p/err"
done
cat "$p/py"
printf '%s\n' 'PASS: all four builds match; three controlled errors rejected per engine'
