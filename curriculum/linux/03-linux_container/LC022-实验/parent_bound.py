import json
from pathlib import Path

def review(case):
    early, late = case
    if early["identity"] != late["identity"]:
        return "wrong-identity", ()
    if early["stage"] >= late["stage"]:
        return "bad-stage", ()
    required = {"root", "parent", "child"}
    capacities = []
    for sample in case:
        caps = sample["caps"]
        outside = sample["outside_target"]
        if set(caps) != required or set(outside) != required:
            return "incomplete-budget", ()
        residues = {k:caps[k]-outside[k] for k in required}
        if min(residues.values()) < 0:
            return "bad-budget", ()
        upper = min(residues.values())
        capacities.append((upper,tuple(sorted(k for k in required if residues[k]==upper))))
    if early["count"] > late["count"]:
        return "counter-regressed", tuple(capacities)
    return "reviewed", (*capacities, late["count"]-early["count"])

def fixtures():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    for name,case in fixtures().items():
        print(name,*review(case))
