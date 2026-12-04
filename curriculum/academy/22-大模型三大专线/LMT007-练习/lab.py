"""Exact ledger for sliding-window target identity; standard library only."""
from collections import Counter
import json

def windows(n, width, step):
    if n < 0 or not 1 <= step < width: raise ValueError("need predecessor overlap")
    return [(a,min(n,a+width)) for a in range(0,n,step)]

def audit(docs,width,step,owners="richest"):
    if owners not in {"richest","first","last"}: raise ValueError(owners)
    rows=[]
    for doc,seq in docs:
        for a,b in windows(len(seq),width,step):
            for g in range(a+1,b):
                rows.append(dict(key=(doc,g), token=seq[g], window=(a,b), history=g-a))
    if len({d for d,_ in docs})!=len(docs): raise ValueError("duplicate document ID")
    hits=Counter(r["key"] for r in rows)
    keep={}
    for idx,r in enumerate(rows):
        k=r["key"]
        if k not in keep or owners=="last" or (
            owners=="richest" and r["history"]>rows[keep[k]]["history"]):
            keep[k]=idx
    return [dict(**r,multiplicity=hits[r["key"]],keep=keep[r["key"]]==idx)
            for idx,r in enumerate(rows)]

if __name__=="__main__":
    print(json.dumps(audit([("duck","BaaaaE")],4,2),indent=2))
