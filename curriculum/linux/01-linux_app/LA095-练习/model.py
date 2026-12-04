import json
from pathlib import Path


def review(c, rows):
    if any(generation != c["round"] or key not in c["keys"] or step not in ("admit", "refuse", "release")
           for generation, step, key in rows):
        return {"verdict": "wrong-scope"}
    decisions, live, released, failed = {}, set(), [], []
    claimed = dict.fromkeys(("admit", "refuse", "release"), 0)
    peak = 0
    for index, (_, step, key) in enumerate(rows):
        claimed[step] += 1
        if step == "release":
            if key not in live:
                failed.append(f"{index}:unowned-release")
            else:
                live.remove(key)
                released.append(key)
        elif key in decisions:
            failed.append(f"{index}:duplicate-decision")
        elif step == "admit" and len(live) == c["capacity"]:
            failed.append(f"{index}:capacity")
        else:
            decisions[key] = step
            if step == "admit":
                live.add(key)
                peak = max(peak, len(live))
    undecided = [key for key in c["keys"] if key not in decisions]
    pending = [key for key in c["keys"] if key in live]
    verdict = "reject" if failed else "hold" if undecided or pending else "paper-balanced"
    return dict(verdict=verdict, claimed=claimed, peak=peak, pending=pending, released=released,
                undecided=undecided, failed=failed)


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for mode, last in d["modes"].items():
        rows = [list(row) for row in d["baseline"]]
        if last is not None:
            rows[-1][-1] = last
        result = review(d["contract"], rows)
        print(f"{mode}: {result}")
