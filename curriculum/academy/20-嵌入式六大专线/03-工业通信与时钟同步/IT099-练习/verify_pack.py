from hashlib import sha256
from itertools import product
from pathlib import Path
import json

FILES=("payload.json","expected.json")
def need(x,y):
    if x!=y:
        raise AssertionError((x,y))
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate member")
        out[k]=v
    return out
def parse(raw):
    def bad(s):
        raise ValueError(s)
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad)
def members(value, keys):
    if type(value) is not dict or set(value)!=set(keys):
        raise ValueError("members")
def verdict(span,limit):
    if type(limit) is not int or not 0<=limit<=10**6:
        raise ValueError("limit")
    if span is None:
        return "NO_EVIDENCE"
    if type(span) is not list or len(span)!=2 or any(type(v) is not int for v in span) or not 0<=span[0]<=span[1]<=10**6:
        raise ValueError("span")
    return "WITHIN" if span[1]<=limit else "ABOVE" if span[0]>limit else "UNPROVEN"
def replay(payload, expected):
    obj=parse(payload)
    members(obj,("format","unit","cases"))
    if type(obj["format"]) is not int or obj["format"]!=1 or obj["unit"]!="tick" or type(obj["cases"]) is not list or not obj["cases"]:
        raise ValueError("contract")
    observed={}
    for row in obj["cases"]:
        members(row,("id","age","limit"))
        key=row["id"]
        if type(key) is not str or not key or key in observed:
            raise ValueError("case id")
        observed[key]=verdict(row["age"],row["limit"])
    if observed!=parse(expected):
        raise ValueError("baseline mismatch")
    return observed

def verify(files, manifest):
    want=manifest.decode("ascii").splitlines()
    if set(files)!=set(FILES) or len(want)!=len(FILES):
        raise ValueError("file set")
    if want!=[sha256(files[k]).hexdigest()+"  "+k for k in FILES]:
        raise ValueError("digest mismatch")
    return replay(*(files[k] for k in FILES))

def reject(f):
    try:
        f()
    except (ValueError,UnicodeError):
        return
    raise AssertionError("invalid case accepted")
def main():
    root=Path(__file__).resolve().parent
    files={k:(root/k).read_bytes() for k in FILES}
    manifest=(root/"manifest.sha256").read_bytes()
    a,b=(files[k] for k in FILES)
    result=verify(files,manifest)
    reject(lambda:verify({**files,FILES[0]:a.replace(b"[5,5]",b"[4,5]")},manifest))
    reject(lambda:verify({FILES[0]:a},manifest))
    reject(lambda:verify(files,b"fake"))
    reject(lambda:replay(a.replace(b'"tick"',b'"ms"'),b))
    reject(lambda:replay(a.replace(b'"format":1',b'"format":true'),b))
    reject(lambda:replay(a.replace(b'"format":1',b'"format":1,"format":1'),b))
    reject(lambda:replay(a.replace(b'"boundary"',b'"too-old"'),b))
    reject(lambda:replay(a.replace(b"[5,5]",b"[6,5]"),b))
    reject(lambda:replay(a,b.replace(b'"WITHIN"',b'"ABOVE"')))
    reject(lambda:replay(a.replace(b'"format":1',b'"format":2'),b))
    n=0
    for lo,hi,limit in product(range(9),repeat=3):
        if lo>hi:
            continue
        outcomes={v<=limit for v in range(lo,hi+1)}
        want="UNPROVEN" if len(outcomes)==2 else "WITHIN" if True in outcomes else "ABOVE"
        need(verdict([lo,hi],limit),want)
        n+=1
    print(f"SYNTHETIC ONLY PASS: 4 manifest cases, 10 fixed rejects, {n} independent integer contrasts")
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":
    main()
