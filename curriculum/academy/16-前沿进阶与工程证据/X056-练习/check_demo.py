import json
from pathlib import Path
import sys

# Independent card diagram: 2x2 has exactly two matchings; for partial_certainty,
# routing 2->2 gives 2+2+1; all four alternatives have two 8-cost crossings.
rows = {
    "symmetric": ("multiple", 4, [[0, 1], [1, 0]], [], [0, 2]),
    "independent_label": ("unique", 4, [[0, 1]], [[0, 0], [1, 1]], [2]),
    "greedy_trap": ("unique", 3, [[1, 0]], [[0, 1], [1, 0]], [0]),
    "partial_certainty": ("multiple", 5, [[0, 1, 2], [1, 0, 2]], [[2, 2]], [1, 3]),
    "no_full": ("infeasible", None, [], [], []),
    "cheap_forbidden": ("unique", 6, [[1, 0]], [[0, 1], [1, 0]], [0]),
    "uncertain_scope": ("missing_scope", None, None, None, None),
}
fields = ("status", "optimum", "solutions", "forced", "diagonal_counts")
expected = {key: dict(zip(fields, row)) for key, row in rows.items()}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
