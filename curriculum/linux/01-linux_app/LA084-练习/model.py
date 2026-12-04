import json
from pathlib import Path


def review(contract, rows):
    live, rejected = {}, 0
    for generation, phase, tick, source in rows:
        if generation != contract["generation"] or contract["roles"].get(phase) != source:
            rejected += 1
            continue
        live.setdefault(phase, []).append(tick)
    phases = ("spawn", "init", "ready", "probe")
    if any(len(values) > 1 for values in live.values()):
        return "conflict", rejected
    if not all(key in live for key in phases):
        return "hold", rejected
    ticks = [live[k][0] for k in phases]
    if ticks != sorted(ticks):
        return "bad-order", rejected
    return ("paper-ready" if ticks[-1] <= contract["deadline"] else "late"), rejected


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    case = load()
    for name, when in case["modes"].items():
        rows = [list(row) for row in case["events"]]
        rows[-1][2] = when
        outcome, excluded = review(case["contract"], rows)
        print(f"{name}: {outcome}; spawn=1 init=4 ready=5 probe={when}; excluded={excluded}")
