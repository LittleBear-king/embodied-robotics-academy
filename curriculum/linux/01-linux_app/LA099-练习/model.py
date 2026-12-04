import json
from pathlib import Path


def review(c, evidence, required, pending):
    ids = [x[0] for x in evidence]
    keys = [x[0] for x in required] + [x[0] for x in pending]
    allowed = set(c["required"]) | set(c["deferred"])
    if len(ids) != len(set(ids)) or len(keys) != len(set(keys)) or set(keys) - allowed:
        return "bad-scope", [], [], []
    lookup = {key: (gen, product, topic) for key, gen, product, topic in evidence}
    confirmed, rejected, missing = [], [], []
    matched = dict(required)
    open_rows = {key: (owner, window, proof) for key, owner, window, proof in pending}
    for key in c["required"]:
        if key in open_rows:
            rejected.append(key)
        elif key not in matched or matched[key] not in lookup:
            missing.append(key)
        elif lookup[matched[key]] != (c["round"], c["artifact"], key):
            rejected.append(key)
        else:
            confirmed.append(key)
    for key in c["deferred"]:
        if key in matched:
            rejected.append(key)
        elif key not in open_rows or not all(open_rows[key]):
            missing.append(key)
    state = "reject" if rejected else "hold" if missing else "paper-handoff-with-open"
    return state, confirmed, rejected, missing


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for name, patch in d["modes"].items():
        row = dict(d, **patch)
        status, confirmed, rejected, missing = review(row["contract"], row["evidence"], row["required"], row["open"])
        print(f"{name}: {status}; claimed={len(row['required'])}/{len(row['open'])} confirmed={confirmed} rejected={rejected} missing={missing}")
