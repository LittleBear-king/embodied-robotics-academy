"""Offline synthetic dual-layer duplicate accounting. No external input."""
from collections import defaultdict
from itertools import permutations
from sys import argv
import json

def summarize(rows):
    envelopes=defaultdict(list)
    for src,ident,proof,edge,outcome,tick in rows:
        envelopes[(src,ident)].append((proof,edge,outcome,tick))
    groups=defaultdict(list)
    result=dict(raw=len(rows),replays=0,source_conflict_rows=0,unknown=0,
                logical_conflict_members=0,semantic_duplicates=0,counted=0)
    for origin,payloads in envelopes.items():
        if len(set(payloads))!=1:
            result["source_conflict_rows"]+=len(payloads)
            continue
        result["replays"]+=len(payloads)-1
        proof,edge,outcome,tick=payloads[0]
        if not proof or edge not in ("accepted","completed"):
            result["unknown"]+=1
            continue
        groups[(proof,edge)].append((outcome,origin))
    compact=[]
    for (proof,edge),items in sorted(groups.items()):
        states={outcome for outcome,_ in items}
        if len(states)!=1:
            result["logical_conflict_members"]+=len(items)
            continue
        result["semantic_duplicates"]+=len(items)-1
        result["counted"]+=1
        compact.append([proof,edge,next(iter(states)),[list(k) for _,k in sorted(items)]])
    return {"balance":result,"confirmed":compact}

def report():
    def need(ok,label):
        if not ok:
            raise ValueError(label)
    first=("A","a1","Q","accepted","ok",5)
    rows=[first,first,("B","b1","Q","accepted","ok",6),
          ("A","a2","Q","completed","ok",7),("B","b2","R","accepted","ok",5),
          ("A","a3",None,"accepted","ok",5),
          ("A","a4","S","accepted","ok",5),("A","a4","T","accepted","ok",5),
          ("A","a5","T","completed","ok",9),("B","b3","T","completed","fail",9)]
    result=summarize(rows)
    need(result["balance"]==dict(raw=10,replays=1,source_conflict_rows=2,unknown=1,
               logical_conflict_members=2,semantic_duplicates=1,counted=3),"balance")
    need([x[:3] for x in result["confirmed"]]==[
        ["Q","accepted","ok"],["Q","completed","ok"],["R","accepted","ok"]],"edges")
    need(result==summarize(rows[::-1]),"full reverse")
    # 720 permutations leave both duplicate layers, missing proof, and independent R intact.
    core=rows[:6]
    baseline=summarize(core)
    n=0
    for order in permutations(core):
        need(summarize(list(order))==baseline,"permutation")
        n+=1
    return {"sample":result,"permutations":n,"mode":"offline-synthetic"}

if __name__=="__main__":
    if argv[1:]!=["--report"]:
        raise SystemExit("supply --report")
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
