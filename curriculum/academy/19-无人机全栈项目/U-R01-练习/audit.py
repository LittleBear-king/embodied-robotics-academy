from pathlib import Path
import sys

records = [line.split() for line in Path("evidence.tsv").read_text().splitlines()]
states = {frozenset(): "MISSING", frozenset({"YES"}): "READY",
          frozenset({"NO"}): "BLOCK", frozenset({"YES", "NO"}): "CONFLICT"}
for line in sys.stdin:
    item, version, target, cutoff, scenario = line.split()
    signs = frozenset(sign for a, v, t, n, case, sign in records
                      if (a, v, t, case) == (item, version, target, scenario)
                      and int(n) <= int(cutoff))
    print(scenario, states[signs])
