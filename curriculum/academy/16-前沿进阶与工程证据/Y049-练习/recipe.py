from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from json import dumps
from math import lcm

KEYS=("schema","unit","split","sources","weights","sampler","fallback","budget","adapter")
BASE={
    "schema":"paper1","unit":"window","split":"roots1",
    "sources":{"A":["a1","a2"],"B":["b1"]},
    "weights":{"A":[2,4],"B":[1,2]},
    "sampler":"flat-ticket-v1","fallback":"reject","budget":4,"adapter":"semantic1"
}
def canonical(obj):
    if type(obj) is not dict or set(obj)!=set(KEYS):
        raise ValueError("fields")
    if any(obj[k]!=BASE[k] for k in ("schema","unit","sampler","fallback")):
        raise ValueError("unsupported policy")
    if any(type(obj[k]) is not str or not obj[k] for k in ("split","adapter")):
        raise ValueError("versions")
    if type(obj["budget"]) is not int or obj["budget"]<1:
        raise ValueError("budget")
    sources,weights=obj["sources"],obj["weights"]
    if type(sources) is not dict or type(weights) is not dict or set(sources)!=set(weights) or not sources:
        raise ValueError("source domains")
    if any(type(k) is not str or not k for k in sources):
        raise ValueError("domain id")
    q={}
    seen=set()
    s={}
    for k,items in sources.items():
        word=weights[k]
        if type(word) is not list or len(word)!=2:
            raise ValueError("weight shape")
        a,b=word
        if type(a) is not int or type(b) is not int or a<0 or b<=0:
            raise ValueError("weight")
        q[k]=F(a,b)
        if type(items) is not list or any(type(i) is not str or not i for i in items):
            raise ValueError("source identity")
        if len(set(items))!=len(items) or seen.intersection(items):
            raise ValueError("duplicate")
        if q[k] and not items:
            raise ValueError("empty positive support")
        seen.update(items)
        s[k]=sorted(items)
    if sum(q.values())!=1:
        raise ValueError("not normalized")
    flat={**obj,"sources":s,"weights":{k:[v.numerator,v.denominator] for k,v in q.items()}}
    return dumps(flat,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")

def masses(obj):
    w={k:F(*v) for k,v in obj["weights"].items()}
    return [(name,w[k]/len(items)) for k,items in sorted(obj["sources"].items())
            for name in sorted(items)]

def via_rank(items,r,total):
    p=F(r,total)
    end=F(0)
    for item,w in items:
        end+=w
        if p<end:
            return item
    raise ValueError("rank")
def via_wheel(items):
    m=lcm(*(w.denominator for _,w in items))
    return tuple(item for item,w in items for _ in range(int(w*m)))

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    frozen=canonical(BASE)
    equiv=deepcopy(BASE)
    equiv["weights"]={"B":[2,4],"A":[1,2]}
    equiv["sources"]={"B":["b1"],"A":["a2","a1"]}
    require(canonical(equiv)==frozen,"semantic-equivalent bytes")
    edited=deepcopy(BASE); edited["split"]="roots2"
    require(canonical(edited)!=frozen,"split changes digest input")
    for field,value in (("fallback","renormalize"),("budget",True),("weights",{"A":[1,2],"B":[1,3]}),
                        ("weights",{"A":[1],"B":[1,2]}),("sources",{"A":[],"B":["b1"]}),("sources",{"A":["b1"],"B":["b1"]})):
        p=deepcopy(BASE); p[field]=value
        try: canonical(p)
        except ValueError: pass
        else: raise SystemExit("must reject")
    items=masses(BASE)
    wheel=via_wheel(items)
    ranks=(0,3,1,2)
    planned=tuple(via_rank(items,r,len(wheel)) for r in ranks)
    require(planned==("a1","b1","a2","b1"),"paper plan")
    delivered=("a1","b1",None,"b1")
    require(sum(x is not None for x in delivered)==3 and delivered!=planned,"no silent substitution")
    cases=0
    for a,b,num,den in product(range(1,5),range(1,5),range(1,9),range(2,10)):
        if not num<den: continue
        obj=deepcopy(BASE)
        obj["weights"]={"A":[num,den],"B":[den-num,den]}
        obj["sources"]={"A":[f"a{i}" for i in range(a)],"B":[f"b{i}" for i in range(b)]}
        canonical(obj)
        items=masses(obj)
        observed=via_wheel(items)
        require(observed==tuple(via_rank(items,i,len(observed)) for i in range(len(observed))),"wheel vs intervals")
        cases+=len(observed)
    print("frozen",sha256(frozen).hexdigest())
    print("plan",planned,"delivered",delivered,"attempts",len(ranks))
    print("integer-rank witnesses",cases)
if __name__=="__main__":
    main()
