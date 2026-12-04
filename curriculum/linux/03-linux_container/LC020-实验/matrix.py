import json
from pathlib import Path

def audit(spec, case):
    if case["identity"] != spec["identity"]:
        return "wrong-envelope", ()
    required = spec["rows"]
    names = [r["layer"] for r in case["rows"]]
    states = []
    for layer, req in required.items():
        found = [r for r in case["rows"] if r["layer"] == layer]
        if len(found) != 1:
            state = "duplicate-row" if found else "missing-row"
        else:
            row = found[0]
            a,b = row["before"],row["after"]
            if row["subject"] != req["subject"]:
                state = "wrong-subject"
            elif a.keys() != b.keys() or a != req["baseline"]:
                state = "wrong-baseline"
            else:
                delta = {key for key in a if a[key] != b[key]}
                if delta != {req["change"]} or b[req["change"]] != req["alternative"]:
                    state = "uncontrolled"
                elif row["records"] != req["records"]:
                    state = "record-mismatch"
                else:
                    state = "checked"
        states.append((layer,state))
    unknown = set(names) - set(required)
    if unknown:
        return "unexpected-row", tuple(states)
    return ("matrix-verified" if all(s=="checked" for _,s in states) else "matrix-not-verified"), tuple(states)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    data=fixture()
    for name,case in data["cases"].items():
        status,notes=audit(data["spec"],case)
        print(name,status,*(f"{layer}:{state}" for layer,state in notes))
