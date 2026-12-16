"""Synthetic printed-sticker certificate; no actual device, data, or calibrator."""
import hashlib
import json
from fractions import Fraction as F
import numpy as np

def freeze(article):
    return json.dumps(article,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")

def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def unique_pairs(rows):
    items={}
    for key,value in rows:
        if key in items:
            raise ValueError("duplicate field")
        items[key]=value
    return items

def samples(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)<2:
        raise ValueError("not enough paper samples")
    if any(not isinstance(row,(list,tuple)) or len(row)!=2 or
           any(type(v) is not int for v in row) for row in rows):
        raise ValueError("integer paper coordinates required")
    if len({x for x,_ in rows})!=len(rows):
        raise ValueError("repeated source position")
    return tuple(tuple(row) for row in rows)

def audit(blob,expected_digest,context,heldout):
    if digest(blob)!=expected_digest:
        return "content-mismatch",None
    try:
        doc=json.loads(blob,object_pairs_hook=unique_pairs)
        if not isinstance(doc,dict) or set(doc)!={"format","context","anchors"} or type(doc["format"]) is not int or doc["format"]!=1:
            return "format",None
        if doc["context"]!=context:
            return "wrong-context",None
        anchors=samples(doc["anchors"])
        check=samples(heldout)
        if len(anchors)!=2 or {x for x,_ in anchors}&{x for x,_ in check}:
            return "not-independent",None
    except (ValueError,TypeError,UnicodeError):
        return "format",None
    (a,b),(c,d)=anchors
    m=F(d-b,c-a)
    t=b-m*a
    if any(m*x+t!=y for x,y in check):
        return "witness-mismatch",None
    coefficients=np.linalg.solve(np.array([[a,1.],[c,1.]]),np.array([b,d],float))
    if not all(abs(float(x)-v)<1e-12 for x,v in zip((m,t),coefficients)):
        raise RuntimeError("independent numerical check")
    return "paper-compatible",(m,t)

def check(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def main():
    p1={"edition":"R1","template":"strip-A","unit":"paper-grid","side":"front"}
    p2={**p1,"edition":"R2"}
    d1={"format":1,"context":p1,"anchors":[[0,1],[1,3]]}
    d2={"format":1,"context":p2,"anchors":[[0,-1],[1,2]]}
    h1=((2,5),(3,7)); h2=((2,5),(3,8))
    b1,b2=freeze(d1),freeze(d2)
    check(audit(b1,digest(b1),p1,h1)==("paper-compatible",(F(2),F(1))),"R1")
    check(audit(b2,digest(b2),p2,h2)==("paper-compatible",(F(3),F(-1))),"R2")
    check(audit(b1,digest(b1),p2,h2)[0]=="wrong-context","revision")
    check(audit(b1,digest(b2),p1,h1)[0]=="content-mismatch","bytes")
    copied=freeze({**d1,"context":p2})
    check(audit(copied,digest(copied),p2,h2)[0]=="witness-mismatch","reseal no proof")
    check(audit(b1,digest(b1),p1,[(0,1),(3,7)])[0]=="not-independent","hold-out overlap")
    check(audit(b1,digest(b1),p1,[(2,5)])[0]=="format","single crossing witness")
    duplicate=b1[:-1]+b',"format":1}'
    check(audit(duplicate,digest(duplicate),p1,h1)[0]=="format","duplicate keys")
    print("8 paper contracts; two valid affine maps independently cross-checked; offline only")
if __name__=="__main__":
    main()
