import json
from pathlib import Path

def replay(model, sample):
    if sample["model"] != model["model"]:
        return "wrong-model", ()
    steps = sample["requests"]
    ns = [row[0] for row in steps]
    if ns != sorted(set(ns)):
        return "bad-order", ()
    cache = {}
    rows = []
    for seq, space, epoch, page in steps:
        key = (space, epoch, page)
        if key in cache:
            token = cache.pop(key)
            cache[key] = token
            rows.append((seq, "hit", token))
            continue
        matches = [x["entries"] for x in model["tables"] if (x["space"], x["epoch"]) == (space, epoch)]
        if len(matches) != 1:
            rows.append((seq, "ambiguous-table" if matches else "missing-table", None))
            continue
        state = matches[0].get(page, "unknown")
        if state in ("unknown", "absent"):
            rows.append((seq, state, None))
            continue
        rows.append((seq, "walk", state))
        cache[key] = state
        if len(cache) > model["capacity"]:
            del cache[next(iter(cache))]
    return "modeled", tuple(rows)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    data = fixture()
    for name, sample in data["samples"].items():
        print(name, *replay(data, sample))
