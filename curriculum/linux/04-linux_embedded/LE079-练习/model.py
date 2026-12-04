from fractions import Fraction
from itertools import product
import json
from pathlib import Path

def random_p(xs):
    if not xs or len(xs)>12 or any(type(v) is not int for v in xs):
        raise ValueError("paper sample")
    observed=abs(sum(xs))
    extreme=0
    for signs in product((-1,1),repeat=len(xs)):
        s=sum(sign*x for sign,x in zip(signs,xs))
        extreme+=abs(s)>=observed
    return Fraction(extreme,2**len(xs))

def score(f):
    used={}
    dropped=[]
    seen=set()
    limit=f["limit"]
    if type(limit) is not int or limit<0:
        raise ValueError("limit")
    for r in f["rows"]:
        k=r["id"]
        if not isinstance(k,str) or not k or k in seen:
            raise ValueError("pair identity")
        seen.add(k)
        if (r["scope"]!=f["context"] or r["order"] not in ("off-on","on-off")
            or any(type(r[z]) is not int or r[z]<0 for z in ("on","off"))):
            dropped.append(k)
        else:
            used[k]=r["on"]-r["off"]
    xs=list(used.values())
    n=len(xs)
    if not n:
        return dict(n=0,diffs=used,excluded=sorted(dropped),mean=None,p=None,median_interval=None,
                    confidence=None,verdict="insufficient")
    lo,hi=min(xs),max(xs)
    confidence=1-Fraction(2,2**n)
    decision=("insufficient" if dropped or confidence<Fraction(95,100) else
             ("compatible-under-model" if lo>=-limit and hi<=limit else
              ("harm-under-model" if lo>limit else "cannot-establish-equivalence")))
    return dict(n=n,diffs=used,excluded=sorted(dropped),mean=str(Fraction(sum(xs),n)),
                p=str(random_p(xs)),median_interval=[lo,hi],confidence=str(confidence),verdict=decision)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps(score(f),sort_keys=True))
