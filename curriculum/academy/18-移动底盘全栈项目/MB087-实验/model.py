from itertools import product
from pathlib import Path
import json


def analyze(card):
    budget,reserve=card["budget"],card["reserve"]
    if type(budget) is not int or type(reserve) is not int or not 0<=reserve<=budget:
        raise ValueError("invalid paper budget")
    limit=budget-reserve
    alloc=card["alloc"]
    if any(v is not None and (type(v) is not int or v<0) for v in alloc.values()):
        raise ValueError("invalid paper allocation")
    base=card["base"]
    groups=card["groups"]
    names=[g["name"] for g in groups]
    if not base or not names or len(set(names))!=len(names):
        raise ValueError("invalid paper phases or groups")
    options=[]
    for group in groups:
        rows=group["options"]
        if not rows or len({r["id"] for r in rows})!=len(rows) or len({r["rank"] for r in rows})!=len(rows):
            raise ValueError("invalid paper choices")
        options.append(sorted(rows,key=lambda r:r["rank"],reverse=True))
    by_group={name:{r["id"] for r in rs} for name,rs in zip(names,options)}
    for refs in [base]+[r["refs"] for rs in options for r in rs]:
        if set(refs)!=set(base) or any(i not in alloc for ids in refs.values() for i in ids):
            raise ValueError("invalid paper references")
    for rs in options:
        for r in rs:
            for name,choices in r.get("requires",{}).items():
                if name not in by_group or not choices or not set(choices)<=by_group[name]:
                    raise ValueError("invalid paper dependency")
    all_rows=[]
    selected=None
    unknown_higher=False
    for combo in product(*options):
        assignment=dict(zip(names,[r["id"] for r in combo]))
        if any(assignment[name] not in choices for r in combo
               for name,choices in r.get("requires",{}).items()):
            row=dict(choice=assignment,state="incompatible",phases=None)
        else:
            phases={}
            for p in base:
                refs=set(base[p]).union(*(r["refs"][p] for r in combo))
                phases[p]=None if any(alloc[i] is None for i in refs) else sum(alloc[i] for i in refs)
            fail=any(x is not None and x>limit for x in phases.values())
            status="over" if fail else "unassessed" if None in phases.values() else "feasible"
            row=dict(choice=assignment,state=status,phases=phases)
            if selected is None and status=="unassessed":
                unknown_higher=True
            if selected is None and status=="feasible":
                selected=row
        all_rows.append(row)
    return dict(limit=limit,chosen=selected,unknown_higher=unknown_higher,rows=all_rows)


if __name__=="__main__":
    case=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(analyze(case),sort_keys=True))
