"""Paper-only permission/withdrawal ledger. This code NEVER deletes anything."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
USES={"study","evaluate"}
def audit(data, requested):
    if requested not in USES: raise ValueError("unknown use")
    objects=data["objects"]; raw=data["permissions"]; revoked=set(data["withdrawn"])
    if not revoked<=set(raw): raise ValueError("unknown withdrawal scope")
    for k,allow in raw.items():
        if not k or not isinstance(allow,list) or not set(allow)<=USES: raise ValueError("bad permission")
    memo={}
    def roots(k,active):
        if k in active: raise ValueError("cycle")
        if k in memo: return memo[k]
        if k not in objects: raise ValueError("missing parent")
        row=objects[k]
        if set(row)!={"parents","source"} or not isinstance(row["parents"],list):
            raise ValueError("bad object")
        p,s=row["parents"],row["source"]
        if p:
            if s is not None or len(set(p))!=len(p): raise ValueError("bad derivation")
            r=set().union(*(roots(x,active|{k}) for x in p))
        else:
            if s not in raw: raise ValueError("missing permission")
            r={s}
        memo[k]=r
        return r
    out={}
    for k in sorted(objects):
        r=roots(k,set())
        removed=sorted(r&revoked)
        absent=sorted(x for x in r if requested not in raw[x])
        out[k]={"sources":sorted(r),"affected_by_withdrawal":removed,
                "missing_scope":absent,"eligible":not (removed or absent)}
    return out
def load(): return json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
if __name__=="__main__": print(json.dumps(audit(load(),"evaluate"),indent=2))
