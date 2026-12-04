import json
from pathlib import Path

def replay(case):
    pool = {}
    seen = set()
    rows = []
    for kind, name, cycle in case["events"]:
        key = (name, cycle)
        if kind == "checkout":
            if key in seen:
                status = "duplicate-cycle"
            else:
                seen.add(key)
                pool[key] = "held"
                status = "checked-out"
        elif kind == "publish":
            if pool.get(key) == "held":
                pool[key] = "published"
                status = "published"
            else:
                status = "no-held-object"
        elif kind == "retire":
            if key in pool:
                del pool[key]
                status = "retired"
            else:
                status = "no-active-object"
        else:
            status = "bad-event"
        active = len(pool)
        published = sum(x == "published" for x in pool.values())
        rows.append((status, active, published, case["retained_slots"]))
    return rows

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in fixture().items():
        print(name)
        for n, row in enumerate(replay(case), 1):
            print(n, *row)
