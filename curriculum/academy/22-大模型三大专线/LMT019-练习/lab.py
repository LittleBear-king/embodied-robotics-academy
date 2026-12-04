"""Bilingual trace audit over synthetic anchors; no automatic translation."""
from collections import Counter
import json
SRC={"p1":{"event":"stand","count":3,"unit":"s","negative":False},
     "p2":{"event":"walk","count":5,"unit":"ms","negative":True},
     "p3":{"event":"roll","count":2,"unit":"deg","negative":False}}
DST={"q1":SRC["p1"].copy(), "q2":dict(SRC["p2"],negative=False),
     "q3":dict(SRC["p3"],unit="rad")}
EDGES=[("p1","q1"),("p2","q2"),("p3","q3")]
def audit(src,dst,edges):
    issues=[]
    s,t=Counter(a for a,_ in edges),Counter(b for _,b in edges)
    def add(kind,source=None,target=None,fields=None):
        issues.append(dict(kind=kind,source=source,target=target,fields=fields or []))
    for a in sorted(src.keys()-s.keys()):add("unmapped_source",a)
    for b in sorted(dst.keys()-t.keys()):add("unmapped_target",target=b)
    for a,b in sorted(edges):
        if a not in src or b not in dst:
            add("unknown_id",a,b);continue
        if s[a]!=1 or t[b]!=1:
            add("cardinality",a,b);continue
        fields=sorted(k for k in src[a].keys()|dst[b].keys() if
                      k not in src[a] or k not in dst[b] or src[a][k]!=dst[b][k])
        if fields:add("anchor_mismatch",a,b,fields)
    return issues

if __name__=="__main__":
    print(json.dumps({"as_proposed":audit(SRC,DST,EDGES),
         "swapped":audit(SRC,DST,[("p1","q2"),("p2","q1"),("p3","q3")])},indent=2))
