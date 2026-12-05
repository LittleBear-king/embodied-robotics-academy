from fractions import Fraction as F
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys

ST=("pass","fail","unknown","aborted","blocked","pending")


def merge(rows):
    found={}
    for key,state in rows:
        if state not in ST:raise ValueError("unknown state")
        if key in found and found[key]!=state:raise ValueError("conflict")
        found[key]=state
    return found


def metrics(states):
    c=[0]*6
    for s in states:c[ST.index(s)]+=1
    p,f,u,a,b,n=c
    attempted=p+f+u+a
    decided=p+f
    ratio=lambda x,y: F(x,y) if y else None
    return (*c,sum(c),attempted,decided,ratio(p,decided),ratio(p,attempted),ratio(p,sum(c)),
            ratio(p+u,attempted))


def links(a,b):
    # Same base case, distinct attempt and revision.
    return a[0]==b[0] and a[1]!=b[1] and a[2]!=b[2]


def main():
    out=Path(sys.argv[1]);out.mkdir()
    states=("pass","pass","fail","pass","fail","pass","unknown","aborted","pass","fail","blocked","pending")
    exported=[(f"C{i+1:02}",s) for i,s in enumerate(states)]
    exported.append(exported[2])
    conflict=False
    try: merge(exported+[("C03","pass")])
    except ValueError: conflict=True
    before=merge(exported)
    rows=[metrics(s) for s in product(ST,repeat=5)]
    render=lambda s:list(map(str,s))
    result=dict(schema="Z080-paper-v1",counts=render(metrics(before.values())),export_rows=len(exported),
        conflict_rejected=conflict,history=[["C03","A1","r1",before["C03"]],["C03","A2","r2","pass"]],
        correct_link=links(("C03","A1","r1"),("C03","A2","r2")),
        invalid_same_attempt=links(("C03","A1","r1"),("C03","A1","r2")),
        secondary_labels=["missing_reference","stop_event","precondition","not_started"],
        case_scope=["old_result_preserved","real_transfer_not_run"],grid_count=len(rows),
        grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
