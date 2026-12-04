"""Offline facts from synthetic cards only; no timer objects or time calls."""
import json
from pathlib import Path


def assess(row):
    stages = ("target", "eligible", "callback", "worker", "finish")
    if set(row) != set(stages) | {"id", "period", "deadline"}:
        raise ValueError("fields")
    if type(row["id"]) is not str or not row["id"]:
        raise ValueError("id")
    for key in stages + ("period", "deadline"):
        x = row[key]
        if x is None and key in stages[1:]:
            continue
        if type(x) is not int or x < 0:
            raise ValueError("ticks")
    target, period, deadline = row["target"], row["period"], row["deadline"]
    if not period or deadline < target:
        raise ValueError("contract")
    known = [row[k] for k in stages if row[k] is not None]
    if any(x > y for x, y in zip(known, known[1:])):
        raise ValueError("causal order")
    gaps = {}
    for a, b in zip(stages, stages[1:]):
        l, r = row[a], row[b]
        gaps[b] = None if l is None or r is None else r - l
    callback, finish = row["callback"], row["finish"]
    if callback is None:
        phase = relative = skipped = None
    else:
        skipped = (callback - target) // period
        phase = target + (skipped + 1) * period
        relative = callback + period
    return dict(gaps=gaps, next_phase=phase, next_relative=relative, skipped=skipped,
                total=None if finish is None else finish - target,
                state="unresolved" if finish is None else "late" if finish > deadline else "ok")


def audit(rows):
    result = {}
    for row in rows:
        entry = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate id")
        result[row["id"]] = entry
    return result


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps(audit(rows), ensure_ascii=False, sort_keys=True))
