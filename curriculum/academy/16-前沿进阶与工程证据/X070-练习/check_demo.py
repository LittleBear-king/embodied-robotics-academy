"""Fixed table from counting pencil marks, not importing lab."""
import json
from pathlib import Path
import sys

def need(condition, why):
    if not condition:
        raise SystemExit(why)

r = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["policy"] == "frozen-paper-v1" and r["observations"] == "synthetic-only", "scope")
fixed = {
    "A": ("pass", (7, 7), (4, 4), (6, 6), (5, 5), (2, 3, 3, 3, 3), "pass", 17, True),
    "B": ("pass", (6, 6), (3, 3), (8, 8), (6, 6), (2, 3, 4, 4, 4), "pass", 16, True),
    "C": ("pass", (6, 6), (3, 3), (6, 6), (4, 4), (2, 3, 3, 2, 2), "pass", 18, True),
    "D": ("fail", (8, 8), (4, 4), (8, 8), (8, 8), (2, -1, 1, 2, 4), "fail", 16, False),
    "E": ("fail", (6, 6), (2, 2), (8, 8), (6, 6), (2, 3, 4, 4, 4), "pass", 16, False),
    "F": ("unknown", (7, 8), (3, 4), (7, 8), (7, 8), (2, 3, None, None, None), "unknown", None, False),
    "H": ("fail", (8, 8), (4, 4), (5, 5), (5, 5), (2, 3, 4, 4, 4), "pass", 16, False),
    "J": ("fail", (5, 6), (1, 2), (4, 5), (2, 3), (2, 3, 4, 4, 4), "pass", 16, False),
    "K": ("pass", (7, 8), (3, 4), (7, 8), (7, 8), (2, 3, 4, 4, 4), "pass", 16, False),
}
rejected = {"G": "configuration_mismatch", "I": "identity_collision_or_scope"}
need(set(r["cards"]) == set(fixed) | set(rejected), "card identity")
for name, why in rejected.items():
    need(r["cards"][name] == {"status": "inadmissible", "reason": why}, name)
gates = {"A": ("pass",)*3, "B": ("pass",)*3, "C": ("pass",)*3, "D": ("pass",)*3,
         "E": ("pass","fail","pass"), "F": ("pass",)*3, "H": ("pass","pass","fail"),
         "J": ("unknown","fail","fail"), "K": ("pass",)*3}
for name, target in fixed.items():
    q = r["cards"][name]
    observed = (q["status"], *(tuple(q[k][:2]) for k in ("accurate", "hard", "timely")),
                tuple(q["correct_and_timely"]), tuple(q["slack"]), q["resource"],
                q["total"], q["rankable"])
    need(observed == target, f"paper numbers: {name}")
    need(tuple(q[k][2] for k in ("accurate", "hard", "timely")) == gates[name], f"gates: {name}")
need(r["front"] == ["A", "B"], "front")
need(r["dominators"] == {"A": [], "B": [], "C": ["A", "B"]}, "dominance witnesses")
print("fixed paper table verified: 11 cards, 3 exact rankable, 2 front")
