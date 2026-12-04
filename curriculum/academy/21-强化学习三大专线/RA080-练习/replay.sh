#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
python3 -B -m unittest -q test_review.py
python3 -B -O -m unittest -q test_review.py
diff <(python3 -B review.py) <(python3 -B -O review.py)
python3 -B review.py
