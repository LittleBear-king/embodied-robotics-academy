import json
from pathlib import Path

FIELDS=("family","revision","boot","layout","profile")

def evaluate(f,rs):
    auth=f["authorized"]
    matrix=f["matrix"]
    if type(auth) is not bool or not matrix or len({r["id"] for r in matrix})!=len(matrix):
        raise ValueError("policy")
    if any(any(not isinstance(r.get(k),str) or not r[k] for k in ("id",*FIELDS)) for r in matrix):
        raise ValueError("matrix")
    c=f["context"]
    got={k:set() for k in FIELDS}
    ignored=0
    for r in rs:
        k=r.get("field")
        v=r.get("value")
        if any(r.get(s)!=c[s] for s in ("target","delivery")) or k not in got or not isinstance(v,str) or not v:
            ignored+=1
        else:
            got[k].add(v)
    conflicts=sorted(k for k,v in got.items() if len(v)>1)
    known={k:next(iter(v)) for k,v in got.items() if len(v)==1}
    unknown=sorted(k for k,v in got.items() if not v)
    possible=sorted(r["id"] for r in matrix if all(r[k]==v for k,v in known.items()))
    if not auth:
        code="policy-not-authorized"
    elif conflicts:
        code="target-conflicting"
    elif not possible:
        code="target-rejected"
    elif unknown:
        code="target-pending"
    else:
        code="target-qualified-paper"
    return dict(status=code,possible=possible,unknown=unknown,conflicts=conflicts,
                ignored=ignored,installed=False,runtime_verified=False)

def records(f,values):
    return [dict(f["context"],field=k,value=v) for k,v in values.items() if v is not None]

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps({k:evaluate(f,records(f,v)) for k,v in f["examples"].items()},sort_keys=True))
