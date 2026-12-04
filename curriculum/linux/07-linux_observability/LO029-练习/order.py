"""Synthetic observation-order bookkeeping. No external reads."""
from itertools import permutations
import json
from sys import argv

def project(rows,closed=False):
    expected=set(range(100,106))
    values={}
    repeated=wrong=backward=0
    high=None
    for epoch,seq,payload in rows:
        if epoch!="recorder@4" or type(seq) is not int or seq not in expected or type(payload) is not str or not payload:
            wrong+=1
            continue
        first=seq not in values
        if first and high is not None and seq<high:
            backward+=1
        high=seq if high is None else max(high,seq)
        candidates=values.setdefault(seq,set())
        if payload in candidates:
            repeated+=1
        candidates.add(payload)
    gaps=sorted(expected-values.keys())
    conflict=sorted(k for k,v in values.items() if len(v)>1)
    covered=sorted(k for k,v in values.items() if len(v)==1)
    return {"covered":covered,"conflict":conflict,"gaps":gaps,
            "gap_status":"none" if not gaps else "missing_at_close" if closed else "pending",
            "backward_first":backward,"repeated":repeated,"wrong":wrong}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    tag="recorder@4"
    prefix=[(tag,100,"A"),(tag,103,"D"),(tag,101,"B"),(tag,105,"F")]
    extra=[(tag,103,"D"),("recorder@5",104,"other"),(tag,105,"changed"),(tag,102,"C")]
    pre=project(prefix)
    final=project(prefix+extra,True)
    complete=project(prefix+[extra[-1],(tag,104,"E")],True)
    need(pre=={"covered":[100,101,103,105],"conflict":[],"gaps":[102,104],"gap_status":"pending",
               "backward_first":1,"repeated":0,"wrong":0},"prefix")
    need(final=={"covered":[100,101,102,103],"conflict":[105],"gaps":[104],
                 "gap_status":"missing_at_close","backward_first":2,"repeated":1,"wrong":1},"final")
    need(complete["gaps"]==[] and complete["conflict"]==[],"successful recovery")
    by={
        "same_eligible_range":final,
        "all_filled":complete,
        "prefix":pre
    }
    def semantic(card):
        return {k:v for k,v in card.items() if k!="backward_first"}
    n=0; reorder=set()
    good=prefix+[extra[-1],(tag,104,"E")]
    for case in permutations(good):
        candidate=project(case,True)
        need(semantic(candidate)==semantic(complete),"arrival independence")
        reorder.add(candidate["backward_first"])
        n+=1
    need(reorder==set(range(6)),"arrival counter contrast")
    return {"views":by,"permutations":n,"reorder_extent":sorted(reorder),"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
