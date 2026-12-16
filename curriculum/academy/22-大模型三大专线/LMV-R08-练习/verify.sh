#!/bin/sh
set -eu
cd "$(dirname "$0")"
p=$(mktemp -d)
trap 'rm -rf "$p"' EXIT
python3 alpha.py > "$p/py"
python3 -O alpha.py > "$p/py-O"
cmp "$p/py" "$p/py-O"
for opt in 0 2; do
  c++ -std=c++17 -Wall -Wextra -Werror -O"$opt" alpha.cpp -o "$p/cpp"
  "$p/cpp" > "$p/cpp-out"
  cmp "$p/py" "$p/cpp-out"
  for mode in twice swap early dark; do
    if "$p/cpp" "$mode" > "$p/log" 2> "$p/err"; then exit 1; fi
    grep -q '^vector ' "$p/err"
  done
done
for mode in twice swap early dark; do
  if python3 alpha.py "$mode" > "$p/log" 2> "$p/err"; then exit 1; fi
  grep -q 'ValueError: vector ' "$p/err"
done
cat "$p/py"
printf '%s\n' 'PASS: all four builds match; four controlled errors rejected per engine'
