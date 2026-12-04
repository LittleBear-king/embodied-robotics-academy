import json
from pathlib import Path

STAGES = ("kernel-start", "archive-ready", "early-entry", "root-observed", "service-observed")

def review(case):
    rows = [r for r in case["rows"] if (r[0], r[1]) == (case["run"], case["clock"])]
    ns = [r[2] for r in rows]
    if ns != sorted(set(ns)):
        return "invalid-seq", (), (), ()
    tick = [r[3] for r in rows]
    if any(a > b for a, b in zip(tick, tick[1:])):
        return "invalid-tick", (), (), ()
    gaps = tuple((a + 1, b - 1) for a, b in zip(ns, ns[1:]) if b > a + 1)
    seen = []
    for _, _, _, t, name, result in rows:
        if name not in STAGES:
            continue
        if name in (x[0] for x in seen):
            return "duplicate-stage", tuple(seen), gaps, ()
        if result == "failed":
            return "reported-failure:" + name, tuple(seen), gaps, ()
        seen.append((name, t))
    missing = tuple(name for name in STAGES if name not in (x[0] for x in seen))
    order = [STAGES.index(name) for name, _ in seen]
    if order != sorted(order):
        return "stage-order", tuple(seen), gaps, missing
    status = "missing" if missing else "observed-with-gaps" if gaps else "observed"
    return status, tuple(seen), gaps, missing

def cases():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    for name, case in cases().items():
        state, seen, gaps, missing = review(case)
        print(name, state, len(seen), gaps, missing)
