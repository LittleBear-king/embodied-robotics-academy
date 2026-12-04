import json
from pathlib import Path


def review(c, r):
    keys = ("round", "old", "new")
    if any(r.get(k) is None for k in keys):
        return "hold", (), ("scope",)
    if any(r[k] != c[k] for k in keys):
        return "reject", ("scope",), ()
    fails, missing = [], []
    steps = ("request", "drain", "exit", "old_probe")
    seq = [r.get(k) for k in steps]
    missing.extend(k for k, t in zip(steps, seq) if t is None)
    known = [t for t in seq if t is not None]
    if known != sorted(known):
        fails.append("order")
    if seq[-1] is not None and seq[-1] > c["deadline"]:
        fails.append("deadline")
    for key in ("compatible", "ownership_clear"):
        value = r.get(key)
        if value is None:
            missing.append(key)
        elif value is not True:
            fails.append(key)
    return ("reject" if fails else "hold" if missing else "paper-return"), tuple(fails), tuple(missing)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for name, changes in d["modes"].items():
        row = dict(d["base"], **changes)
        result, failed, missing = review(d["contract"], row)
        print(f"{name}: {result}; request={row['request']} drain={row['drain']} exit={row['exit']} old-probe={row['old_probe']} failed={list(failed)} missing={list(missing)}")
