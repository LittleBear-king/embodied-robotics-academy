import json
from pathlib import Path

def replay(case):
    views = {name: {} for name in case["rights"]}
    seed = case["seed"]
    rows = []
    for name, op, page, value in case["events"]:
        if name not in views:
            rows.append(("unknown-view", None))
            continue
        if page not in seed:
            rows.append(("unmapped-label", None))
            continue
        if op not in case["rights"][name]:
            rows.append(("denied", None))
            continue
        cache = views[name]
        state, current = cache.get(page, ("empty", seed[page]))
        if op == "read":
            label = "first-read" if state == "empty" else "already-visible"
            if state == "empty":
                cache[page] = ("base", current)
        elif op == "write":
            label = {"empty":"first-private-write", "base":"base-to-private", "private":"private-write"}[state]
            current = value
            cache[page] = ("private", current)
        else:
            label = "unknown-op"
            current = None
        rows.append((label, current))
    return rows

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in fixture().items():
        print(name, replay(case))
