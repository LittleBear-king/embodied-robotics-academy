"""Paper tracepoint evidence. Reads only accompanying artificial JSON."""
import json
from pathlib import Path

POINTS=("接纳点","答复点")
CATALOG=frozenset((*POINTS,"基线点","额外点"))


def nat(x):
    return type(x) is int and x>=0


def valid_key(key):
    return (type(key) is list and len(key)==4 and nat(key[0]) and nat(key[2])
            and all(type(key[i]) is str and key[i] for i in (1,3)))


def valid_modes(values):
    return (type(values) is list and all(type(s) is str and s in CATALOG for s in values)
            and len(values)==len(set(values)))


def valid_window(w):
    return (type(w) is list and len(w)==3 and nat(w[1]) and w[1]>0
            and all(type(w[i]) is str and w[i] for i in (0,2)))


def audit(environment,scope,baseline,requested,actual,capture,key,restored):
    if (type(environment) is not list or len(environment)!=3
            or not all(type(x) is str and x for x in environment)
            or not valid_key(key) or not valid_modes(scope) or set(scope)!=set(POINTS)
            or baseline["environment"]!=environment or not valid_modes(baseline["enabled"])
            or not valid_window(baseline["window"])):
        raise ValueError("paper contract")
    pre=set(baseline["enabled"])
    tail="unverified"
    if (restored is not None and restored["environment"]==environment
            and valid_modes(restored["enabled"])):
        tail="restored" if set(restored["enabled"])==pre else "different"

    def verdict(tag,bounds=None,result=None):
        return tag,bounds,result,tail

    if (requested["environment"]!=environment or not valid_modes(requested["enabled"])
            or set(requested["enabled"])!=set(scope)):
        return verdict("scope")
    if actual is None or actual["environment"]!=environment or not valid_modes(actual["enabled"]):
        return verdict("intervention-unproved")
    if set(actual["enabled"])!=pre.union(scope):
        return verdict("intervention-diverged")
    if (baseline["complete"] is not True or capture["complete"] is not True
            or not valid_window(capture["window"]) or capture["window"]!=baseline["window"]):
        return verdict("coverage")
    matches={p:[] for p in POINTS}
    for row in capture["events"]:
        if type(row) is not list or len(row)!=6:
            raise ValueError("event shape")
        point,clock,owner,lo,hi,result=row
        if (point not in POINTS or type(clock) is not str or not clock or not valid_key(owner)
                or not nat(lo) or not nat(hi) or not lo<=hi<capture["window"][1]
                or (point==POINTS[0] and result is not None)
                or (point==POINTS[1] and result not in ("ok","reject"))):
            raise ValueError("event semantics")
        if owner==key:
            matches[point].append((clock,lo,hi,result))
    totals=[len(matches[p]) for p in POINTS]
    if max(totals)>1:
        return verdict("ambiguous")
    if min(totals)==0:
        return verdict("missing")
    (ca,a,b,_),(cb,c,d,result)=(matches[p][0] for p in POINTS)
    if not ca==cb==capture["window"][2]:
        return verdict("clock")
    if d<a:
        return verdict("reverse")
    if c<b:
        return verdict("overlap")
    return verdict("paired",(c-b,d-a),result)


def main():
    data=json.loads(Path(__file__).with_name("cases.json").read_text())
    print(json.dumps(audit(**data),ensure_ascii=False))


if __name__=="__main__":
    main()
