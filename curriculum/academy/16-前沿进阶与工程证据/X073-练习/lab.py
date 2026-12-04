"""Offline projection of made-up half-open intervals onto source episodes."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path

ROOTS={"S/0":12,"S/1":12,"Q/0":8}
R0,R1,Q="S/0","S/1","Q/0"
P={
    "base":((R0,2,10),),
    "mixed":((R0,0,3),(Q,2,6)),
    "unresolved":((None,0,2),),
}
# Additional clips identified by local name; two fold assignments.
CASES={
    "overlap":({"t":((R0,0,6),),"e":((R0,4,10),)},["t"],["e"]),
    "adjacent":({"t":((R0,0,4),),"e":((R0,4,8),)},["t"],["e"]),
    "nested":({"t":(("base",1,4),),"e":(("base",3,6),)},["t"],["e"]),
    "repeated_slots":({"t":((R0,0,3),(R0,0,3)),"e":((Q,0,3),)},["t"],["e"]),
    "multi_parent":({"t":(("mixed",2,5),),"e":((Q,3,6),(R1,0,3))},["t"],["e"]),
    "epoch_reset":({"t":((R0,2,7),),"e":((R1,2,7),)},["t"],["e"]),
    "known_overlap_and_gap":({"t":((R0,0,4),("unresolved",0,2)),"e":((R0,3,6),)},["t"],["e"]),
    "source_gap_only":({"t":(("unresolved",0,2),),"e":((Q,2,4),)},["t"],["e"]),
    "out_of_bounds":({"t":(("base",6,9),),"e":((Q,2,4),)},["t"],["e"]),
}

def project(personal):
    nodes={**P,**personal}
    cache={}
    def resolve(i, path=()):
        if i in ROOTS:
            return [(i,0,ROOTS[i])]
        if i in path:
            raise ValueError("cycle")
        if i in cache:
            return cache[i]
        if i not in nodes:
            raise ValueError("missing_parent")
        dest=[]
        for parent, start, stop in nodes[i]:
            if start < 0 or stop <= start:
                raise ValueError("invalid_interval")
            if parent is None:
                dest.append((None,0,stop-start))
                continue
            cursor=0
            for r,a,b in resolve(parent, path+(i,)):
                end=cursor+b-a
                lower,upper=max(start,cursor),min(stop,end)
                if lower<upper:
                    dest.append((r,a+lower-cursor,a+upper-cursor))
                cursor=end
            if stop>cursor:
                raise ValueError("out_of_bounds")
        cache[i]=dest
        return dest
    return resolve

def merge(ranges):
    result=[]
    for a,b in sorted(ranges):
        if result and a<=result[-1][1]:
            result[-1][1]=max(result[-1][1],b)
        else:
            result.append([a,b])
    return result

def fold(keys, resolve):
    known=defaultdict(list)
    gap,raw=0,0
    for key in keys:
        for r,a,b in resolve(key):
            raw+=b-a
            if r is None:
                gap+=b-a
            else:
                known[r].append((a,b))
    merged={k:merge(v) for k,v in sorted(known.items())}
    size=sum(b-a for v in merged.values() for a,b in v)
    return {"raw_slots":raw,"known_unique":size,"unresolved_slots":gap,"by_root":merged}

def audit(card):
    nodes,t,e=card
    try:
        resolve=project(nodes)
        left,right=fold(t,resolve),fold(e,resolve)
    except ValueError as exc:
        return {"status":"invalid_manifest","reason":str(exc)}
    overlap={}
    shared=sorted(set(left["by_root"])&set(right["by_root"]))
    for r in shared:
        pieces=[]
        for a,b in left["by_root"][r]:
            for c,d in right["by_root"][r]:
                lo,hi=max(a,c),min(b,d)
                if lo<hi:
                    pieces.append((lo,hi))
        if pieces:
            overlap[r]=merge(pieces)
    exact=not (left["unresolved_slots"] or right["unresolved_slots"])
    direct=sum(b-a for v in overlap.values() for a,b in v)
    status=("same_source" if shared else "disjoint_sources" if exact else "unknown_source")
    return {"status":status,"train":left,"test":right,"shared_roots":shared,
            "overlap_by_root":overlap,"known_overlap":direct,
            "overlap_exact":direct if exact else None}

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir",type=Path,required=True)
    args=parser.parse_args()
    report={"scope":"synthetic_only","unit":"source_cell","cards":{k:audit(v) for k,v in CASES.items()}}
    args.new_dir.mkdir()
    (args.new_dir/"report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
