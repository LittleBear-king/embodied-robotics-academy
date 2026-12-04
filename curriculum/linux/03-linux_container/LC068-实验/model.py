import hashlib
import json
from pathlib import Path


def map_id(n, ranges):
    if type(n) is not int or n<0:
        raise ValueError("id")
    candidates=[]
    for display,canonical,length in ranges:
        if length<1 or display<0 or canonical<0:
            raise ValueError("range")
        if display<=n<display+length:
            candidates.append(canonical+n-display)
    return ("ok",candidates[0]) if len(candidates)==1 else (
        ("unmapped",None) if not candidates else ("ambiguous",None))


def compare(f):
    left,right=f["left"],f["right"]
    if left[:2]!=right[:2]:
        return dict(identity="different",owner="unproved",data="unproved",ids=[])
    lids=[map_id(left[i],f["maps"][i-2]) for i in (2,3)]
    rids=[map_id(right[i],f["maps"][i]) for i in (2,3)]
    if any(state!="ok" for state,_ in lids+rids):
        owner="unproved"
    elif lids==rids:
        owner="equal"
    else:
        owner="different"
    a,b=[hashlib.sha256(row[4].encode("utf-8")).hexdigest() for row in (left,right)]
    return dict(identity="equal",owner=owner,data="equal" if a==b else "different",
                ids=[lids,rids])


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for c in raw["cases"]:
        shared={k:[v[:] if isinstance(v,list) else v for v in row] for k,row in raw["base"].items()}
        for key,changes in c.get("edit",{}).items():
            for col,value in changes:
                shared[key][col]=value
        yield c,shared


if __name__=="__main__":
    for c,f in examples():
        print(c["name"],json.dumps(compare(f)))
