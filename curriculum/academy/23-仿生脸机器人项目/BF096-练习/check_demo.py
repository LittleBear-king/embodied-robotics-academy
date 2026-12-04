"""Independent hand table and compiler-free conservation checks."""
from fractions import Fraction as F
import json
from pathlib import Path
import sys

EXPECTED={1:(314,216),4:(536,504),5:(610,600),6:(684,696),8:(832,888)}
STATES={
    "invalid_target":{"state":"INVALID_TARGET"},
    "duplicate":{"state":"DUPLICATE_ID"},
    "wrong_reserve_basis":{"state":"BASIS_CONFLICT","row":"a-reserve"},
    "wrong_history_scope":{"state":"BASIS_CONFLICT","row":"retired-tool"},
    "bad_policy":{"state":"BASIS_CONFLICT","row":"a-kit"},
    "bogus_qty":{"state":"INVALID_QUANTITY_OR_RATE","row":"b-drive"},
    "missing_reserve":{"state":"INCOMPLETE_SCOPE"}
}
def verify(r):
    if r["contract"]!="BF096-paper-v1" or r["currency"]!="paper-credit":
        raise ValueError("wrong ledger")
    cs=r["results"]
    if set(cs)!=set(STATES)|{f"target_{n}" for n in EXPECTED}:
        raise ValueError("card inventory")
    for key,v in STATES.items():
        if cs[key]!=v:
            raise ValueError(key)
    for n,vals in EXPECTED.items():
        v=cs[f"target_{n}"]
        if (v["state"],v["target"],v["historic"],v["analytic_intersection"])!=("PAPER_COMPARABLE",n,100,"60/11"):
            raise ValueError("scope or crossing")
        if v["minimum_build"]!=(["B"] if n<=5 else ["A"]):
            raise ValueError("boundary choice")
        for s,total,extra,unit in zip("AB",vals,(32,38),(74,96)):
            x=v["variants"][s]
            if x["build"]!=total or x["unit"]!=unit or x["fixed"]!=total-n*unit or x["reserve"]!=extra:
                raise ValueError("bucket ledger")
            if F(x["allocated_average"])*n!=total or x["planned_outlay"]-total!=extra:
                raise ValueError("scope conservation")
            if x["historical_plus_plan"]-x["planned_outlay"]!=100:
                raise ValueError("historic isolation")
    print("BF096 PASS: 12 paper cards, separate future, reserve and historic balances")

if __name__=="__main__":
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(json.loads(p.read_text(encoding="utf-8")))
