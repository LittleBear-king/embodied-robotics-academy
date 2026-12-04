"""Synthetic approval snapshots and deterministic manifest diff; no real licenses."""
from hashlib import sha256
import json

SNAPSHOTS={
 "r1":{"A":("allowed","allowed"),"B":("allowed","allowed"),"C":("allowed","unknown"),
       "D":("allowed","allowed"),"E":("unknown","unknown")},
 "r2":{"A":("denied","allowed"),"B":("allowed","allowed"),"C":("allowed","unknown"),
       "D":("allowed","allowed"),"E":("unknown","unknown")},
}
# Each alternative lists exact leaf provenance from a separately built candidate.
CATALOG={
 "alignment":[("mixed-v1",["A","B"]),("independent-v2",["B"])],
 "short":[("short-v1",["D"])],
 "old-only":[("old-only-v1",["A"])],
 "unclear":[("unclear-v1",["E"])],
 "internal":[("internal-v1",["C"])],
 "missing":[("missing-v1",["F"])],
}
def build(revision,purpose,catalog=CATALOG):
    if purpose not in {"train","publish"}: raise ValueError("unsupported purpose")
    col={"train":0,"publish":1}[purpose]; snapshot=SNAPSHOTS[revision]
    chosen={}; rejected={}
    for key,options in sorted(catalog.items()):
        for version,roots in options:
            if not roots: raise ValueError("no provenance")
            reasons=sorted({f"{s}:{snapshot[s][col] if s in snapshot else 'missing'}"
                            for s in roots if s not in snapshot or snapshot[s][col]!="allowed"})
            if reasons:
                if version in rejected: raise ValueError("repeated version")
                rejected[version]=reasons
            else:
                chosen[key]=dict(version=version,roots=sorted(set(roots)))
                break
    body=dict(snapshot=revision,purpose=purpose,chosen=chosen,rejected=rejected)
    return dict(**body,digest=sha256(json.dumps(body,sort_keys=True,separators=(",",":")).encode()).hexdigest())

def diff(before,after):
    if before["purpose"]!=after["purpose"]: raise ValueError("purposes differ")
    a,b=before["chosen"],after["chosen"]
    return dict(kept=sorted(k for k in a.keys()&b.keys() if a[k]==b[k]),
                changed=sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]),
                added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()))

if __name__=="__main__":
    a,b=build("r1","train"),build("r2","train")
    print(json.dumps(dict(before=a,after=b,delta=diff(a,b),publish_r2=build("r2","publish")),indent=2))
