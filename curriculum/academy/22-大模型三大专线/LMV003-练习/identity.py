"""Synthetic frame identity fixtures, never touches cameras."""
from fractions import Fraction
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
DIV={"pixels-v1":1,"tenths-v2":10}
FIELDS={"stream","epoch","seq","version","u"}
def audit(rows):
    hits={}
    retry=0
    result=[]
    for r in rows:
        if type(r) is not dict or r.keys()!=FIELDS: raise ValueError("malformed fields")
        s,e,n,v,u=(r[k] for k in ("stream","epoch","seq","version","u"))
        if any(type(x) is not str or not x.strip() for x in (s,e,v)) or any(type(x) is not int or x<0 for x in (n,u)):
            raise ValueError("malformed values")
        if v not in DIV: raise ValueError("unknown representation")
        key=(s,e,n)
        if key in hits:
            if hits[key]!=(v,u): raise ValueError("identity collision")
            retry+=1; continue
        hits[key]=(v,u)
        x=Fraction(u,DIV[v])
        result.append(dict(identity=list(key),source_version=v,raw_u=u,decoded_px=str(x)))
    return dict(unique=len(result),exact_retries=retry,records=result)
def load(): return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__": print(json.dumps(audit(load()),indent=2))
