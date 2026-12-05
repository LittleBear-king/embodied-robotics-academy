from fractions import Fraction as F
from pathlib import Path
import json


def left(v):
    return -v[1],v[0]


def reference(spec):
    h=F(spec["h"])
    l,r=map(F,spec["wheels"])
    if h<=0 or l+r<=0 or l==r:
        raise ValueError("not a classroom forward arc")
    radius=h*(l+r)/(r-l)
    p=tuple(map(F,spec["start"]))
    e=tuple(map(F,spec["forward"]))
    if len(e)!=2 or len(p)!=2 or sum(q*q for q in e)!=1:
        raise ValueError("invalid classroom planar basis")
    n=left(e)
    labels={}
    for name,c,s in spec["phases"]:
        c,s=F(c),F(s)
        if name in labels or c*c+s*s!=1 or radius*s<0:
            raise ValueError("invalid classroom phase")
        P=tuple(p[i]+radius*(s*e[i]+(1-c)*n[i]) for i in range(2))
        E=tuple(c*e[i]+s*n[i] for i in range(2))
        labels[name]=(P,E)
    if not labels:
        raise ValueError("empty paper phase plan")
    return labels


def table(scope,paper,phases):
    if paper["scope"]!=scope:
        return {}
    result={}
    for key,x,y,a,b in paper["rows"]:
        if key not in phases or key in result:
            raise ValueError("unknown or repeated paper phase")
        result[key]=((F(x),F(y)),(F(a),F(b)))
    return result


def pair_equal(a,b):
    return None if a is None or b is None else [a[0]==b[0],a[1]==b[1]]


def classify(values):
    if any(r is not None and not all(r) for r in values):
        return "mismatch"
    if any(r is None for r in values):
        return "incomplete"
    return "match"


def report(spec):
    expected=reference(spec)
    result={}
    for rec in spec["pairs"]:
        A,B=(table(spec["scope"],rec[tag],expected) for tag in ("A","B"))
        audit={key:{"A-ref":pair_equal(A.get(key),ref),"B-ref":pair_equal(B.get(key),ref),
                    "A-B":pair_equal(A.get(key),B.get(key))} for key,ref in expected.items()}
        result[rec["id"]]=dict(per_phase=audit,
            status={tag:classify([r[tag] for r in audit.values()]) for tag in ("A-ref","B-ref","A-B")})
    return result


if __name__=="__main__":
    print(json.dumps(report(json.loads(Path(__file__).with_name("cases.json").read_text())),sort_keys=True))
