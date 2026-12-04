import json
from pathlib import Path
import sys

# Fixed independent paper totals: first 8+12+20=40, later sum 53, pooled sum 93.
def card(n, xs, avg, bounds, count):
    return dict(plan=n, exact=xs, mean_exact=avg, budget_bounds=bounds,
                counts=dict(zip(("pass", "miss", "unknown"), count)))


expected = {
    "budget": 10,
    "first_scheduled": card(5, [8,12,20], "40/3", ["1/5","2/5"], [1,3,1]),
    "later_scheduled": card(10, [4,4,5,5,5,6,7,8,9], "53/9", ["9/10","1"], [9,0,1]),
    "all_scheduled": card(15, [4,4,5,5,5,6,7,8,8,9,12,20], "31/4", ["2/3","4/5"], [10,3,2]),
    "paired_first_second": {"A": -8, "D": -1, "E": -12},
    "paired_mean": "-7",
    "first_available_index": {"A": 1, "B": 2, "C": 2, "D": 1, "E": 1},
    "records": {
        "A": [["observed",12],["observed",4],["observed",5]],
        "B": [["censored",20],["observed",5],["observed",4]],
        "C": [["missing",None],["observed",6],["missing",None]],
        "D": [["observed",8],["observed",7],["observed",9]],
        "E": [["observed",20],["observed",8],["observed",5]],
    },
}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent paper ledger differs")
print("independent paper ledger agrees")
