"""Deterministic cover sheet for the local synthetic temperature fixture."""
from hashlib import sha256
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
NAMES=("input.json","deps.json")
def fingerprint(data): return {"bytes":len(data),"sha256":sha256(data).hexdigest()}
def build(payloads):
    if set(payloads)!=set(NAMES): raise ValueError("expected exactly the two named inputs")
    data=json.loads(payloads["input.json"])
    deps=json.loads(payloads["deps.json"])
    if set(data)!={"scenario","values_c"} or data["scenario"]!="indoor-paper": raise ValueError("not the exercise fixture")
    vals=data["values_c"]
    if not isinstance(vals,list) or any(v is not None and type(v) is not int for v in vals): raise ValueError("bad synthetic integer fixture")
    keys={"interpreter","packages","modules","network","equipment"}
    if type(deps) is not dict or set(deps)!=keys or not isinstance(deps["modules"],list): raise ValueError("bad dependency declaration")
    if deps["network"] is not False or deps["equipment"] is not False: raise ValueError("offline exercise only")
    return {"cover_version":1,"scope":"synthetic and offline only",
            "inputs":{k:fingerprint(payloads[k]) for k in NAMES},
            "fixture_summary":{"total":len(vals),"missing":vals.count(None),
                               "zero":sum(v==0 for v in vals)},
            "declared_dependencies":deps,
            "commands":["python3 cover.py","python3 -m unittest -v test_cover"]}
def rendered(payloads):
    return json.dumps(build(payloads),indent=2,sort_keys=True)+"\n"
if __name__=="__main__": print(rendered({k:(HERE/k).read_bytes() for k in NAMES}),end="")
