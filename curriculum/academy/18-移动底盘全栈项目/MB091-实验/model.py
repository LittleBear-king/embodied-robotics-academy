from pathlib import Path
import json


def diagnose(points,hypotheses,scenario):
    observed={}
    conflicts=set()
    ignored=[]
    scope=scenario["scope"]
    start,end=scenario["window"]
    if type(start) is not int or type(end) is not int or start>=end:
        raise ValueError("invalid paper evidence window")
    if not points or not hypotheses:
        raise ValueError("empty paper model")
    for row in hypotheses.values():
        if set(row)!=set(points) or any(not q or set(q)-{0,1} for q in row.values()):
            raise ValueError("invalid paper hypothesis")
    for i,(key,t,p,role,value) in enumerate(scenario["evidence"]):
        if scope!=key:
            ignored.append((i,"scope"))
        elif type(t) is not int or not start<=t<end:
            ignored.append((i,"window"))
        elif points.get(p)!=role:
            ignored.append((i,"source"))
        elif type(value) is not int or value not in (0,1):
            ignored.append((i,"value"))
        elif p in observed and observed[p]!=value:
            conflicts.add(p)
        else:
            observed[p]=value
    if conflicts:
        return dict(state="conflicting evidence",ignored=ignored,conflicts=sorted(conflicts),
                    compatible=None,excluded=None,next=None)
    excluded={}
    compatible=[]
    for name,row in hypotheses.items():
        bad=sorted(p for p,v in observed.items() if v not in row[p])
        if bad:
            excluded[name]=bad
        else:
            compatible.append(name)
    ranking=[]
    if compatible:
        for p in sorted(set(points)-set(observed)):
            counts=[sum(value in hypotheses[h][p] for h in compatible) for value in (0,1)]
            ranking.append((max(counts),p,counts))
        ranking.sort()
    return dict(state="compatible" if compatible else "none in model",ignored=ignored,
                conflicts=[],compatible=sorted(compatible),excluded=excluded,next=ranking or None)


if __name__=="__main__":
    fixture=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps({s["id"]:diagnose(fixture["points"],fixture["hypotheses"],s)
                      for s in fixture["scenarios"]},sort_keys=True))
