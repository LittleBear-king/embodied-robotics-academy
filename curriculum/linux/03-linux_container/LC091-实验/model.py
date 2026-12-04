"""Read-only review of fictional version evidence; not a deployment tool."""
import json
from pathlib import Path

FIELDS=("release","target","epoch","image","schema","config","effective")

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def review(contract, observed):
    if any(type(contract.get(f)) is not str or not contract[f] for f in FIELDS):
        raise ValueError("incomplete contract")
    failed=[]
    for f in FIELDS:
        v=observed.get(f)
        if v is None:
            failed.append("missing:"+f)
        elif type(v) is not str or not v:
            raise ValueError("invalid evidence")
        elif v != contract[f]:
            failed.append("mismatch:"+f)
    if failed:
        return "blocked",tuple(failed)
    return "paper_match",()

def reports(d):
    expected,observed=d["contract"],d["observed"]
    print("baseline",*review(expected,observed))
    for name,change in d["variants"].items():
        print(name,*review(expected,dict(observed,**change)))
    print("real_rollout_and_adoption=NOT_RUN")

if __name__=="__main__":
    reports(load())
