import json
from pathlib import Path
import sys

# Fixed hand table: circle first three consecutive I cells after a witnessed R.
# RI??II: RR -> none, RI -> (3,5), IR -> none, II -> (1,3).
rows = {
    "clean": ("RRIIII", [[2, 4]], [1], 0, "exact"),
    "interrupt": ("RIIRIII", [[4, 6]], [1], 0, "exact"),
    "right_edge": ("RII", [], [], 1, "not-witnessed"),
    "left_cut": ("IIII", [], [], 1, "not-witnessed"),
    "gap_early": ("RI?III", [[1, 3], [3, 5]], [1, 1], 0, "bounded"),
    "gap_tail": ("RII?", [[1, 3]], [1], 1, "conditional"),
    "double_gap": ("RI??II", [[1, 3], [3, 5]], [1, 1], 2, "conditional"),
    "resumes": ("RIIIRI", [[1, 3]], [1], 0, "exact"),
}
keys = ("word", "possible_pairs", "pair_counts", "without_witness", "class")
expected = {"rule": {"streak": 3, "previous_R": True, "slot_base": 0},
            "scenes": {k: dict(zip(keys, row)) for k, row in rows.items()}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
