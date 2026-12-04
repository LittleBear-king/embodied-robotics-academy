"""Synthetic train/holdout conflict audit; no real file or data mutation."""
from collections import Counter,defaultdict
import json
ROWS=(("a","x","near1","train"),("b","x","near2","train"),
      ("c","y","near2","holdout"),("d","y","near3","holdout"),
      ("e","z","near4","holdout"),("f","w","near5","train"))

def audit(rows):
    known=set(); meta={k:defaultdict(Counter) for k in ("source","cluster")}
    parent={}
    def root(x):
        while parent[x]!=x: x=parent[x]
        return x
    for doc,src,cluster,split in rows:
        if not doc or doc in known or split not in {"train","holdout"}: raise ValueError("invalid row")
        known.add(doc)
        for kind,key in (("source",src),("cluster",cluster)):
            if key: meta[kind][key][split]+=1
        # Empty metadata is a missing-value marker, never a shared group.
        keys=[("doc",doc)]+[(k,v) for k,v in (("source",src),("cluster",cluster)) if v]
        for k in keys: parent.setdefault(k,k)
        for k in keys[1:]:
            a,b=sorted([root(k),root(keys[0])]); parent[b]=a
    groups=defaultdict(dict); unknown=[]
    for doc,src,cluster,split in rows:
        groups[root(("doc",doc))][doc]=split
        if not src or not cluster: unknown.append(doc)
    table={kind:{k:{s:c[s] for s in ("train","holdout")} for k,c in sorted(g.items())}
           for kind,g in meta.items()}
    conflicts={kind:[k for k,c in g.items() if c["train"] and c["holdout"]]
               for kind,g in table.items()}
    components=sorted((d for d in groups.values()),key=lambda v:sorted(v))
    return dict(table=table,conflicts=conflicts,unknown=sorted(unknown),
        components=[dict(docs=sorted(g),train=list(g.values()).count("train"),
                        holdout=list(g.values()).count("holdout")) for g in components])
if __name__=="__main__":
    print(json.dumps(audit(ROWS),indent=2))
