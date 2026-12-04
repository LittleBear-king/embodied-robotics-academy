import hashlib
import json
from pathlib import Path
from types import MappingProxyType

BASE=MappingProxyType({"/":("dir",None),"/studio":("dir",None),
                       "/studio/card":("file","base-card"),
                       "/studio/guide":("file","base-guide")})

def fingerprint(base):
    return hashlib.sha256(json.dumps(dict(base),sort_keys=True,
                                     separators=(",",":")).encode()).hexdigest()

def simulate(events, modes):
    if any(type(v) is not bool for v in modes.values()):
        raise ValueError("MODE")
    uppers={v:{} for v in modes}
    canonical=fingerprint(BASE)
    receipt=[]
    for view,op,path,value in events:
        if view not in modes:
            raise ValueError("VIEW")
        if op not in ("read","write","hide") or path not in BASE or BASE[path][0]!="file":
            raise ValueError("INPUT")
        if op=="write" and not isinstance(value,str) or op!="write" and value is not None:
            raise ValueError("VALUE")
        u=uppers[view]
        status="OBSERVED"
        if op!="read":
            if not modes[view]:
                status="DENIED_VIEW"
            else:
                u[path]=value
                status="HIDDEN" if op=="hide" else "STORED_UPPER"
        v=u.get(path,BASE[path][1])
        origin="HIDE" if v is None else "U:"+view if path in u else "L"
        if fingerprint(BASE)!=canonical:
            raise RuntimeError("BASE_CHANGED")
        receipt.append([status,v,origin])
    return receipt

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for name,modes,events,want in data:
        try:
            got=simulate(events,modes)
        except ValueError as e:
            got=str(e)
        yield name,got,want

if __name__=="__main__":
    r=list(cases())
    print("synthetic-base-sha256",fingerprint(BASE))
    for n,a,b in r:
        print(n,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in r))
