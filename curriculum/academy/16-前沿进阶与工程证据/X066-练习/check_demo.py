import json
from pathlib import Path
import sys

# Independent shaded rectangles on the paper strip plus manual fractions.
rows = {
    "A": (10,8,"4/3",30,"5",6,"15/4","eligible"),
    "B": (11,9,"3/2",30,"5",7,"10/3","eligible"),
    "C": (12,10,"5/3",30,"5",8,"3","over_segment_peak"),
    "D": (12,11,"11/6",32,"16/3",6,"32/11","over_energy"),
    "E": (11,8,"4/3",22,"11/3",4,"11/4","eligible"),
    "F": (12,11,"11/6",None,None,None,None,"missing_segment"),
    "G": (12,12,"2",None,None,None,None,"different_boundary"),
}
fields = ("raw","qualified","qualified_rate","energy","avg_power","peak_segment_power","energy_per_qualified","status")
expected = {"window":6,"planned":12,"limits":[30,7],"cases": {k:dict(zip(fields,row)) for k,row in rows.items()},
            "eligible":["A","B","E"],"exact_budget_eligible":["A","B"],
            "best_throughput":"B","best_energy_per_result":"E"}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent paper ledger differs")
print("independent paper ledger agrees")
