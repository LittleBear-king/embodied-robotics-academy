import json
from pathlib import Path
import sys


def count_table(p, f, u):
    return {"pass": p, "fail": f, "unknown": u}


# Independent pencil ledger: count colored boxes; look for the four checks on the same card.
# A local boxes 14 explicit + 3 unknown at most; B 13 explicit + 4 unknown at most.
expected = {
    "A": {"cards": ["PPPP", "PPPF", "PPPF", "PPP?", "PFPP", None],
          "prefix": count_table(4, 1, 1), "endpoint": count_table(2, 2, 2),
          "whole": count_table(1, 3, 2),
          "whole_rows": ["pass", "fail", "fail", "unknown", "fail", "unknown"],
          "whole_rate": ["1/6", "1/2"], "local_cell_rate": ["7/9", "17/18"], "missing_cards": 1},
    "B": {"cards": ["PPPP", "PPPP", "PPPP", "PFPF", "PP?P", None],
          "prefix": count_table(3, 1, 2), "endpoint": count_table(4, 1, 1),
          "whole": count_table(3, 1, 2),
          "whole_rows": ["pass", "pass", "pass", "fail", "unknown", "unknown"],
          "whole_rate": ["1/2", "5/6"], "local_cell_rate": ["13/18", "17/18"], "missing_cards": 1},
}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent hand table differs")
print("independent hand table agrees")
