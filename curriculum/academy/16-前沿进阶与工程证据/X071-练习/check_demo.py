"""Hand-drawn connected sets and fit references, independent from lab.py."""
import json
from pathlib import Path
import sys

def need(condition, why):
    if not condition:
        raise SystemExit(why)

r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need((r["scope"],r["claim"])==("synthetic-only","held-out-episode"),"scope")
expected = {
    "clean": ("pass_on_manifest", [], [], []),
    "siblings": ("fail", [["a1","b1"]], ["common_source:a1:b1:a0","episode:a1:b1"], []),
    "transitive": ("fail", [["a1","b1"]], ["ancestor:a1:b1","common_source:a1:b1:a0"], []),
    "canonical_copy": ("fail", [["a1","b1"]], ["payload:a1:b1"], []),
    "shared_fit": ("fail", [], ["learned_statistic:b1"], []),
    "unknown_root": ("unknown", [], [], ["root:b1"]),
    "known_failure_and_gap": ("fail", [["a1","b1"]], ["payload:a1:b1"], ["root:b1"]),
    "chain_of_groups": ("fail", [["a1","a2","b1"]], ["payload:a2:b1"], []),
    "unknown_fit_input": ("unknown", [], [], ["fit_input:unresolved"]),
}
need(set(r["cards"])==set(expected),"manifest case scope")
for name, target in expected.items():
    v=r["cards"][name]
    need(tuple(v[k] for k in ("verdict","crossing_components","local_witnesses","gaps"))==target,name)
print("independent paper table: 9 cards, 6 failures, 2 unresolved, 1 scoped pass")
