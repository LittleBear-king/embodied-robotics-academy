#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT HUP INT TERM
cd "$tmp"
${CC:-cc} -std=c11 -Wall -Wextra -Werror -O2 "$src/fd_ledger.c" -o fd_ledger
./fd_ledger
