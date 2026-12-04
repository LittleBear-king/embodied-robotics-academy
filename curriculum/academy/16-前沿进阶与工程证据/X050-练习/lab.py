import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path

BASE={"A":6,"B":6,"C":4,"D":4}
COMPLETE=dict(zip(BASE,(7,6,3,5)))

def assess(counts,invalid=()):
    rows={}
    options=[]
    for key,b in BASE.items():
        n=counts[key]
        status="wrong_contract" if key in invalid else "missing" if n is None else "eligible"
        options.append([n] if status=="eligible" else list(range(9)))
        rows[key]=dict(base=b,seen=n,qualifier=status,
                       delta=str(F(n-b,8)) if status=="eligible" else None)
    passed=fail=0
    gains=[]
    for values in product(*options):
        ds=[F(x-y,8) for x,y in zip(values,BASE.values())]
        avg=sum(ds,F())/len(BASE)
        gains.append(avg)
        if avg>0 and min(ds)>=F(-1,8):
            passed+=1
        else:
            fail+=1
    bad=[k for k,r in rows.items() if r["delta"] is not None and F(r["delta"])<F(-1,8)]
    state="not_comparable" if invalid else ("accept" if not fail else ("reject" if not passed else "unresolved"))
    return dict(rows=rows,gain_band=list(map(str,(min(gains),max(gains)))),
                observed_guard_violations=bad,feasible_pass=passed,feasible_fail=fail,state=state)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",required=True,type=Path)
    dest=p.parse_args().new_dir
    report=dict(complete=assess(COMPLETE),
                guard=assess(dict(zip(BASE,(8,8,2,6)))),
                missing=assess(COMPLETE|{"D":None}),
                incompatible=assess(COMPLETE,("D",)),
                zero=assess(BASE))
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
