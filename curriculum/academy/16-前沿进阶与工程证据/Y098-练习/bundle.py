"""Exact synthetic fixtures only. No network, subprocess, models or devices."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json

NAMES=("input.json","expected.json","manifest.sha256")
FROZEN_MANIFEST="ec7d2304f3552f4ff55c6b0ac829f64989d8a35e6c4c87e3b82d4f0a4fd5a910"

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def fingerprint(b):
    return sha256(b).hexdigest()

def verify(files):
    if files.keys()!=set(NAMES):
        return False
    raw=files["manifest.sha256"]
    if fingerprint(raw)!=FROZEN_MANIFEST:
        return False
    expected="".join(f"{fingerprint(files[n])}  {n}\n" for n in NAMES[:2]).encode()
    return expected==raw

def result(left,right):
    out=[]
    for k,v in sorted(left.items()):
        if k not in right:
            out.append([k,"missing",None])
        else:
            delta=right[k]-v
            out.append([k,"different" if delta else "exact",delta])
    return {"pairs":out}

def reference(a,b):
    keys=[*sorted(a)]
    out={k:[k,"missing",None] for k in keys}
    for x,y in product(a.items(),b.items()):
        if x[0]==y[0]:
            out[x[0]]=[x[0],"exact" if x[1]==y[1] else "different",y[1]-x[1]]
    return {"pairs":[out[k] for k in keys]}

def main():
    root=Path(__file__).resolve().parent / "纸面包"
    files={}
    for n in NAMES:
        p=root/n
        must(p.resolve(strict=True)==p and p.is_file(),n)
        with p.open("rb") as f:
            files[n]=f.read(4097)
        must(len(files[n])<=4096,n)
    must(verify(files),"frozen bytes mismatch")
    data=json.loads(files[NAMES[0]])
    g=result(data["left"],data["right"])
    must(g==reference(data["left"],data["right"]),"independent paper join")
    raw=(json.dumps(g,ensure_ascii=True,sort_keys=True,separators=(",",":"))+"\n").encode()
    must(raw==files[NAMES[1]],"saved expected output mismatch")
    for n in NAMES:
        must(not verify({k:v for k,v in files.items() if k!=n}),"missing accepted")
        must(not verify({**files,n:files[n]+b"X"}),"modified accepted")
    must(not verify({**files,"extra":b"x"}),"unexpected mapping key")
    n=0
    for a0,a1,b0,b1 in product((None,0,1,2),repeat=4):
        a={k:v for k,v in zip(("i0","i1"),(a0,a1)) if v is not None}
        b={k:v for k,v in zip(("i0","i1"),(b0,b1)) if v is not None}
        must(result(a,b)==reference(a,b),(a,b))
        n+=1
    print(raw.decode(),end="")
    print(f"independent_paper_tables={n} negative_checks=7")

if __name__=="__main__":
    main()
