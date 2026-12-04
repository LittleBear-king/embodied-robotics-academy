import json
from pathlib import Path
import sys

# Independent paper evidence cards: A4-0, F11-10, D12-6; do not subtract G's clocks.
rows = {
    "A": ("delivered", 4, "pass"),
    "B": ("no_capture", None, "miss"),
    "C": ("ingress_drop", None, "miss"),
    "D": ("delivered", 6, "miss"),
    "E": ("no_sink_witness", None, "miss"),
    "F": ("delivered", 1, "pass"),
    "G": ("incomparable_clock", None, "unknown"),
    "H": ("still_inflight", None, "miss"),
}
expected = {"window": 18, "deadline": 4,
            "cases": {k: dict(zip(("state","age","budget"), v)) for k, v in rows.items()},
            "counts": {"planned":8,"captured":7,"accepted":6,"inference_finished":5,"raw_sink_rows":5,
                       "distinct_sink_ids":4,"timed_sink_ids":3},
            "sink_comparable_order": ["A","F","D"], "planned_budget_bounds": ["1/4","3/8"]}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent paper ledger differs")
print("independent paper ledger agrees")
