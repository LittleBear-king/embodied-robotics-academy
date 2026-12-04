import json
from pathlib import Path
import sys

# Independent paper table: draw triangles about origin and arrow components along (6,8).
fields = ("vector", "length2", "dot", "projection_coeff", "goal_residual2", "direction")
forward = ([3, 4], 25, 50, "1/2", 25, "positive")
stationary = ([0, 0], 0, 0, "0", 100, "stationary")
rows = {
    "forward": ([4, 6], "paper", forward),
    "reverse": ([-2, -2], "paper", ([-3, -4], 25, -50, "-1/2", 225, "negative")),
    "perpendicular": ([-3, 5], "paper", ([-4, 3], 25, 0, "0", 125, "transverse")),
    "mirror_label": ([-3, 6], "paper", ([-4, 4], 32, 8, "2/25", 116, "positive")),
    "zero": ([1, 2], "paper", stationary),
    "rotated_known": ([-6, 4], "quarter_turn", forward),
    "unknown_frame": ([4, 6], "unknown", None),
}
expected = {"start": [1, 2], "goal_vector": [6, 8],
            "cases": {k: {"input_end": end, "frame": frame, "metrics": dict(zip(fields, row)) if row else None}
                      for k, (end, frame, row) in rows.items()},
            "paths": {"direct": {"segment_squared": [25], "net": dict(zip(fields, forward))},
                      "detour": {"segment_squared": [9, 16], "net": dict(zip(fields, forward))},
                      "return": {"segment_squared": [25, 25], "net": dict(zip(fields, stationary))}}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
