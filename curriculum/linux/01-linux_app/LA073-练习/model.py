import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

def simulate(page_bytes,initial,writes):
    if type(page_bytes) is not int or page_bytes<1 or not initial or not all(type(x) is int for x in initial):
        raise ValueError("contract")
    base={f"p{i}":v for i,v in enumerate(initial)}
    maps={role:list(base) for role in ("parent","child")}
    pages=dict(base)
    history=[]
    for i,value in writes:
        if type(i) is not int or not 0<=i<len(initial) or type(value) is not int:
            raise ValueError("write")
        ident=maps["child"][i]
        shared=ident==maps["parent"][i]
        if shared:
            ident=f"c{i}"
            maps["child"][i]=ident
        pages[ident]=value
        history.append((i,shared))
    counts=Counter(p for refs in maps.values() for p in refs)
    return {"unique":sum(page_bytes for _ in counts),"history":history,
            "roles":{role:{"values":[pages[i] for i in refs],"pages":refs,
                          "rss":len(refs)*page_bytes,
                          "pss":sum(Fraction(page_bytes,counts[i]) for i in refs),
                          "private":sum(page_bytes for i in refs if counts[i]==1)}
                     for role,refs in maps.items()}}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for mode in ("control","write"):
        r=simulate(f["page_bytes"],f["initial"],f[mode])
        print(mode,r)
