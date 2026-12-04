import json
from pathlib import Path
import sys

# Independent ruled-paper checks. Runs serial finish at 3/6/9/12/16/20/23/26;
# two four-card packs finish at 11 and 24.
def results(n, values, pending, mean, rate, status):
    return {"available": n, "latencies": values, "pending_ages": pending,
            "mean_complete": mean, "completion_rate_per_tick": rate, "budget": status}


expected = {"arrival": [0,1,2,7,13,17,18,20], "deadline": 8, "audit_end": 22,
            "policies": {
                "serial": {"rows": [[0,0,3],[1,3,6],[2,6,9],[7,9,12],[13,13,16],
                                    [17,17,20],[18,20,23],[20,23,26]], "busy": 24,
                           "per_item_busy": "3", "drain_end": 26,
                           "full": results(8,[3,5,7,5,3,3,5,6],[],"37/8","4/13",[8,0,0]),
                           "at_22": results(6,[3,5,7,5,3,3],[4,2],"13/3","3/11",[6,0,2])},
                "batch4": {"rows": [[0,7,11],[1,7,11],[2,7,11],[7,7,11],[13,20,24],
                                    [17,20,24],[18,20,24],[20,20,24]], "busy": 8,
                           "per_item_busy": "1", "drain_end": 24,
                           "full": results(8,[11,10,9,4,11,7,6,4],[],"31/4","1/3",[4,4,0]),
                           "at_22": results(4,[11,10,9,4],[9,5,4,2],"17/2","2/11",[1,4,3])},
            }}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent paper ledger differs")
print("independent paper ledger agrees")
