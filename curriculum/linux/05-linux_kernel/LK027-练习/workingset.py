import json
from pathlib import Path

def replay(case):
    resident = set()
    removed = set()
    history = []
    width = case["width"]
    rows = []
    for op, key in case["events"]:
        if op == "touch":
            status = "resident-hit" if key in resident else "after-reclaim" if key in removed else "first-seen"
            resident.add(key)
            removed.discard(key)
            history.append(key)
        elif op == "reclaim" and key in resident:
            resident.remove(key)
            removed.add(key)
            status = "reclaimed"
        elif op == "reclaim":
            status = "not-resident"
        else:
            status = "sample"
        rows.append((status, tuple(sorted(resident)), tuple(sorted(set(history[-width:])))))
    return rows

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in fixture().items():
        print(name)
        for n, row in enumerate(replay(case), 1):
            print(n, *row)
