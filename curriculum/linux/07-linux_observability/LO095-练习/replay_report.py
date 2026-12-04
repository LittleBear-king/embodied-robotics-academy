import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json

START={"a":1,"b":2,"c":3,"d":2,"e":1,"f":3}
ROWS=[(1,"a",1,4,14),(2,"b",1,7,17),(2,"b",1,7,18),
      (3,"c",1,10,18),(4,"d",0,7,19),(5,"f",1,None,18)]

def check(ok, why):
    if not ok:
        raise RuntimeError(why)

def encode(rows):
    ordered=sorted(rows,key=lambda r:(r[0],r[-1]))
    obj={"rows":ordered,"start":START}
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")

def digest(rows):
    return sha256(encode(rows)).hexdigest()

def classify(start,end,limit):
    return "timely" if end-start<=limit else "late"

def replay(rows,limit):
    unique={}
    for eid,key,era,end,_ in rows:
        core=(key,era,end)
        check(eid not in unique or unique[eid]==core,"conflicting fixture")
        unique[eid]=core
    statuses={}
    blockers=Counter()
    for key in START:
        group=[(era,end) for label,era,end in unique.values() if label==key]
        check(len(group)<=1,"multiple endpoints")
        if not group:
            blockers["missing"]+=1
        elif group[0][0]!=1:
            blockers["era"]+=1
        elif group[0][1] is None:
            blockers["clock"]+=1
        else:
            statuses[key]=classify(START[key],group[0][1],limit)
    return len(unique),Counter(statuses.values()),blockers

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    orig=replay(ROWS,5)
    check(orig==(5,Counter(timely=2,late=1),Counter(era=1,missing=1,clock=1)),"original ledger")
    newer=replay(ROWS,4)
    check(newer==(5,Counter(timely=1,late=2),orig[-1]),"changed policy")
    changed=[(1,"a",1,5,14),*ROWS[1:]]
    check(replay(changed,5)==orig and digest(changed)!=digest(ROWS),"same summary counterexample")
    check(encode(ROWS[::-1])==encode(ROWS) and replay(ROWS[::-1],5)==orig,"reorder changed result")
    check(replay(ROWS[:2]+ROWS[3:],5)==orig and digest(ROWS[:2]+ROWS[3:])!=digest(ROWS),"observation multiplicity")
    text='{"rows":[[1,"a",1,4,14],[2,"b",1,7,17],[2,"b",1,7,18],[3,"c",1,10,18],[4,"d",0,7,19],[5,"f",1,null,18]],"start":{"a":1,"b":2,"c":3,"d":2,"e":1,"f":3}}'
    check(encode(ROWS)==text.encode("ascii"),"independent byte projection")
    try:
        replay([*ROWS,(2,"b",1,8,20)],5)
    except RuntimeError as e:
        check(str(e)=="conflicting fixture","wrong rejection")
    else:
        raise RuntimeError("conflict accepted")
    grid=0
    for start,end,limit in product(range(5),range(6),range(4)):
        expected="timely" if end in range(start+limit+1) else "late"
        check(classify(start,end,limit)==expected,"deadline comparator")
        grid+=1
    check(grid==120 and 18-20==-2,"coverage fixture")
    print(f"contract=LO095-v1 planned=6 observations=6 unique=5 outcome=2/1/3 "
          f"changed_policy=1/2/3 same_totals_different_input=1 conflict_rejects=1 grid={grid} input_sha256={digest(ROWS)}")

if __name__=="__main__":
    main()

