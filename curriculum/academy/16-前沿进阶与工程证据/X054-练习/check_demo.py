import json
from pathlib import Path
import sys

# Hand subtraction along a drawn number line. No import or formulas from lab.
rows = {
    "shared": ([1], "late", "all", "comparable"),
    "unlinked": ([-2, 1, 4], "mixed", "mixed", "comparable"),
    "early": ([-3, -2], "early", "none", "comparable"),
    "late": ([3, 5], "late", "none", "comparable"),
    "edges": ([-1, 2], "mixed", "all", "comparable"),
    "equal": ([0], "equal", "all", "comparable"),
    "cross_epoch": (None, None, None, "cross_epoch"),
    "missing_event": (None, None, None, "missing_event"),
}
keys = ("differences", "direction", "tolerance", "reason")
expected = {"tolerance": [-1, 2], "scenes": {k: dict(zip(keys, row)) for k, row in rows.items()},
            "cancellation": {"errors": [-2, 2, 0], "signed_mean": "0", "absolute_mean": "4/3", "within": 2}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
