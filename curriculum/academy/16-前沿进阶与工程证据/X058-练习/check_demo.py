import json
from pathlib import Path
import sys

# By handwritten clock: the first qualifying pair ends at 6, 8, never-through-6,
# never-through-4, 6, 4-or-6, or 5-if-confirmed. Subtract declared onset.
rows = {
    "at_budget": ("exact", [4], [], ["pass"]),
    "late": ("exact", [6], [], ["miss"]),
    "split_gate": ("right-censored", [], [4], ["miss"]),
    "short": ("right-censored", [], [2], ["unknown"]),
    "ambiguous_onset": ("bounded", [3, 5], [], ["miss", "pass"]),
    "hole_before": ("bounded", [3, 5], [], ["miss", "pass"]),
    "hole_at_tail": ("conditional", [4], [4], ["miss", "pass"]),
    "alien_clock": ("uncomparable", None, None, None),
}
fields = ("evidence", "durations", "right_censor_ages", "verdicts")
expected = {"deadline": 4, "cases": {key: dict(zip(fields, row)) for key, row in rows.items()}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
