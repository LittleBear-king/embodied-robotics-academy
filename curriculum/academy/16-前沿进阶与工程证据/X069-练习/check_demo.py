import json
from pathlib import Path
import sys


# Graph-paper slopes: early_recovers outside on (2/3,2), late on (5,6],
# carry already outside at zero and equal at 1/2. No formulas from lab.
def card(rows, low, contact, initial, duration, prefix, endpoint):
    return dict(ledger=rows, lowest_slack=low, violation_infimum=contact, initially_violating=initial,
                violation_duration=duration, prefix=prefix, endpoint=endpoint)


expected = {"window":6,"allowance":[2,3],"cases":{
    "safe": card([[0,0,2,2],[1,2,5,3],[3,10,11,1],[4,11,14,3],[6,17,20,3]],
                 1,None,False,"0","pass","pass"),
    "early_recovers": card([[0,0,2,2],[1,6,5,-1],[3,10,11,1],[4,12,14,2],[6,16,20,4]],
                           -1,"2/3",False,"4/3","miss","pass"),
    "exact_end": card([[0,0,2,2],[1,1,5,4],[3,7,11,4],[4,10,14,4],[6,20,20,0]],
                       0,None,False,"0","pass","pass"),
    "late_exceeds": card([[0,0,2,2],[1,2,5,3],[3,8,11,3],[4,11,14,3],[6,23,20,-3]],
                         -3,"5",False,"1","miss","miss"),
    "carry_debit": card([[0,3,2,-1],[1,4,5,1],[3,6,11,5],[4,7,14,7],[6,9,20,11]],
                        -1,"0",True,"1/2","miss","pass"),
    "missing_middle": card(None,None,None,None,None,"unknown","unknown"),
}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent graph paper differs")
print("independent graph paper agrees")
