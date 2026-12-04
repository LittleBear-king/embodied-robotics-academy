import json
from pathlib import Path
import sys

# Hand witness cards from the lecture. No import, runner reuse, or fixture-derived expectation.
expected = {
    "X051-boundary": {"touch": "0", "equal": "1"},
    "X052-cycle": {"restart": 1, "two": 2},
    "X053-stop": {"first": [1, 3], "last_state": "I", "no_complete": None},
    "X054-lag": {"base": 1, "both_shifted": 1, "only_reference_shifted": -2},
    "X055-direction": {"squared": [25, 25], "dot": [50, -50]},
    "X056-alignment": {"same_cost": [[0, 1], [1, 0]], "forbidden_cross": [[0, 1]]},
    "X057-shape": {"endpoints": 0, "aligned": 8},
    "X058-recovery": {"at_limit_or_no": [[4], [4], ["miss", "pass"]], "confirmed": [[4], [], ["pass"]]},
    "X059-task": {"prefix_then_fail": [3, "fail"], "prefix_then_pass": [3, "pass"],
                  "endpoint_but_missing": [2, "unknown"]},
}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees: nine witness families")
