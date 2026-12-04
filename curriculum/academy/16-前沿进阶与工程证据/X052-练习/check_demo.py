import json
from pathlib import Path
import sys

# Fixed hand table; no import from lab. For A??C, the nine pairs AA AB AC BA BB BC CA CB CC:
# 0,1,0,0,1,1,0,0,0. BC alone closes in slot 2; AB and BB close in slot 3.
rows = {
    "clean": ("ABCAABC", [2], [1], [2, 6], [2, 6]),
    "plateau": ("AAABBCCABC", [2], [1], [5, 9], [5, 9]),
    "restart": ("ABABC", [1], [1], [4], [4]),
    "unfinished": ("CABCAB", [1], [1], [3], [3]),
    "one_gap": ("AB?ABC", [1, 2], [2, 1], [5], [2, 5]),
    "two_gaps": ("A??C", [0, 1], [6, 3], [], [2, 3]),
    "constant": ("AAAA", [0], [1], [], []),
    "left_unknown": ("?BC", [0, 1], [2, 1], [], [2]),
    "right_unknown": ("AB?", [0, 1], [2, 1], [], [2]),
}
keys = ("word", "counts", "multiplicities", "forced_closings", "possible_closings")
expected = {label: dict(zip(keys, row)) for label, row in rows.items()}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
