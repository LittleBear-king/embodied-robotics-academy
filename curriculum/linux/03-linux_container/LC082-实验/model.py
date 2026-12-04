"""Pure static fictional capabilities; no system or container interfaces."""
import json
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def audit(p, c):
    parts = c["capabilities"]
    if type(parts) is not list or any(type(k) is not str or not k for k in parts):
        raise ValueError("bad capability list")
    if len(set(parts)) != len(parts) or type(c["no_gain"]) is not bool:
        raise ValueError("bad receipt")
    if (c["identity"],c["epoch"]) != (p["identity"],p["epoch"]):
        return "foreign", (), (), "unproven"
    actual, required, allowed = set(parts), set(p["required"]), set(p["allowed"])
    missing, extra = tuple(sorted(required-actual)), tuple(sorted(actual-allowed))
    probe = "unexpected_allow" if p["probe"] in actual else "controlled_denial"
    tag = "qualified" if not missing and not extra and c["no_gain"] and probe=="controlled_denial" else "reject"
    return tag, missing, extra, probe

def recover(p, candidate, baseline):
    first = audit(p,candidate)
    if first[0]=="qualified":
        return "not_needed",first
    second = audit(p,baseline)
    return ("paper_only" if second[0]=="qualified" else "unproven"),first

if __name__=="__main__":
    d=load()
    for name, patch in {"baseline":{},**d["variants"]}.items():
        print(name,*recover(d["policy"],dict(d["expected"],**patch),d["expected"]))
    print("real_capability_measurement=NOT_RUN")
