"""Deterministic character-shingle threshold audit on synthetic documents."""
import itertools
import json
import unicodedata
from fractions import Fraction as F

def shingles(s,k=2):
    if k<1: raise ValueError("positive width required")
    s="".join(ch for ch in unicodedata.normalize("NFC",s) if not ch.isspace())
    return {s[i:i+k] for i in range(len(s)-k+1)}

def jac(a,b):
    return F(len(a&b),len(a|b)) if a|b else None

def cluster(docs,threshold,k=2):
    threshold=F(threshold)
    if not 0<threshold<=1: raise ValueError("threshold in (0,1]")
    sets={d:shingles(s,k) for d,s in docs.items()}
    parent={d:d for d in sets}; edges=[]; pairs=[]
    def root(x):
        while x!=parent[x]:
            parent[x]=parent[parent[x]]
            x=parent[x]
        return x
    for a,b in itertools.combinations(sorted(sets),2):
        r=jac(sets[a],sets[b])
        pairs.append([a,b,str(r) if r is not None else None])
        if r is not None and r>=threshold:
            x,y=sorted([root(a),root(b)]); parent[y]=x
            edges.append([a,b])
    groups={}
    for d in sorted(sets): groups.setdefault(root(d),[]).append(d)
    return dict(pairs=pairs,edges=edges,groups=list(groups.values()))

DEMO={"A":"甲乙丙丁","B":"甲乙丙丁戊","C":"乙丙丁戊"}
if __name__=="__main__":
    print(json.dumps({p:cluster(DEMO,p) for p in ("3/4","4/5")},ensure_ascii=False,indent=2))
