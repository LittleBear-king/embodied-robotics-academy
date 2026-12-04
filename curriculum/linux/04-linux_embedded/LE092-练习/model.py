import json
from pathlib import Path

STAGES = ("early", "kernel", "root")
DOMAIN = {"early":("E1","E2"), "kernel":("K1","K2"), "root":("R1","R2","R3")}
CATALOG = {"a":("E1","K1","R1"),"b":("E1","K2","R2"),
           "c":("E2","K2","R2"),"d":("E2","K2","R3")}


def analyze(card):
    if type(card) is not dict or set(card) != {"id","run","observations"}:
        raise ValueError("card structure")
    if any(type(card[k]) is not str or not card[k] for k in ("id","run")):
        raise ValueError("card identity")
    seen = {stage:set() for stage in STAGES}
    skipped = []
    if type(card["observations"]) is not list:
        raise ValueError("observation list")
    for i, obs in enumerate(card["observations"]):
        if type(obs) is not list or len(obs) != 4 or any(type(v) is not str or not v for v in obs):
            raise ValueError("observation structure")
        run, stage, label, role = obs
        if stage not in DOMAIN or label not in DOMAIN[stage] or role not in ("claim","witness"):
            raise ValueError("observation category")
        reasons = []
        if run != card["run"]:
            reasons.append("different-run")
        if role != "witness":
            reasons.append("non-witness")
        if reasons:
            skipped.append({"index":i,"reasons":reasons})
        else:
            seen[stage].add(label)
    candidates = {k:items for k,items in CATALOG.items()
                  if all(not seen[s] or seen[s] == {items[i]} for i,s in enumerate(STAGES))}
    stages = {}
    for i,s in enumerate(STAGES):
        labels = sorted({row[i] for row in candidates.values()})
        status = ("inconsistent" if not candidates else "witnessed" if seen[s] else
                  "catalog-inferred" if len(labels) == 1 else "undetermined")
        stages[s] = {"status":status,"possible":labels,"observed":sorted(seen[s])}
    return {"id":card["id"],"candidates":list(candidates),"stages":stages,"skipped":skipped,
            "complete_direct_coverage":bool(candidates) and all(seen.values()),
            "permits_real_action":False}


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([analyze(row) for row in rows], sort_keys=True, indent=2))
