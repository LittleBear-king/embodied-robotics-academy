import json,sys,hashlib
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
expected={
    "good":("valid",True,4,True),
    **{k:("valid",False,None,False) for k in
       ("rehashed_wrong_view","wrong_skin","wrong_run","wrong_cal","bad_cal_registry","baseline_overlaps")},
    **{k:("unverified",True,None,False) for k in ("tampered","missing","extra")},
    **{k:("valid",True,4,False) for k in
       ("permission_unknown","permission_revoked","wrong_purpose","wrong_audience","wrong_docs")},
    "new_bytes_old_permission":("valid",True,5,False),
    "unknown_rule":("valid",True,None,False),
}
if set(d["raw"])!=set(expected) or set(d["result"])!=set(expected):
    raise SystemExit("case set mismatch")
for k,(i,v,g,e) in expected.items():
    want=dict(integrity=i,identity=v,delta=g,rehearsal_eligible=e,transferred=False)
    if d["result"][k]!=want: raise SystemExit("witness mismatch: "+k)
    m,assets=d["raw"][k]
    pairs={(n,hashlib.sha256(s.encode()).hexdigest()) for n,s in assets.items()}
    if (pairs==set(m["links"].items()))!=(i=="valid"): raise SystemExit("checksum: "+k)
    if g is not None:
        nums=[int(assets[m[field]["name"]]) for field in ("sample","baseline")]
        if sum(a*b for a,b in zip(nums,(1,-1)))!=g: raise SystemExit("delta: "+k)
print("PASS BF048: 17 synthetic packages; hashes, fixed witness ledger, no transfer")
