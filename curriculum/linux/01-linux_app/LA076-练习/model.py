import json
from pathlib import Path

def present(x):
    return isinstance(x,str) and bool(x)

def review(object,loaders,libraries):
    name,abi,interp,needed=(object[k] for k in ("name","abi","interp","needed"))
    if (not present(name) or not present(abi) or not present(interp) or not interp.startswith("/")
            or not isinstance(needed,list) or not all(present(x) and "/" not in x for x in needed)
            or len(set(needed))!=len(needed) or
            not all(present(p) and p.startswith("/") and present(a) for p,a in loaders.items())):
        raise ValueError("invalid contract")
    d={}
    seen=set()
    for scope,lib,kind in libraries:
        if not all(map(present,(scope,lib,kind))) or "/" in lib or (scope,lib) in seen:
            raise ValueError("inventory")
        seen.add((scope,lib))
        d.setdefault(lib,[]).append((scope,kind))
    found=loaders.get(interp)
    stage="missing" if found is None else "wrong-abi" if found!=abi else "matched"
    directs={}
    for need in needed:
        entries=d.get(need,[])
        fits=[s for s,a in entries if a==abi]
        directs[need]=("candidate",fits[0]) if len(fits)==1 else (
            "ambiguous" if fits else "wrong-abi" if entries else "missing",None)
    verdict=("interpreter-block" if stage!="matched" else "direct-evidence-block"
             if any(x[0]!="candidate" for x in directs.values()) else "static-candidates")
    return name,stage,directs,verdict

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    for label,image in f["modes"].items():
        print(label,json.dumps(review(f["object"],**image)))
