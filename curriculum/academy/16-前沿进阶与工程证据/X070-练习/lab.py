#!/usr/bin/env python3
"""Offline paper case. No model, data file, device or process is measured."""
from argparse import ArgumentParser
import json
from pathlib import Path

IDS = tuple(f"Q{i}" for i in range(1, 9))
HARD = IDS[4:]
TIMES = (1, 3, 4, 6)

def make(profile, wrong, late, *, missing=(), quality="one", resources="one", duplicate=False):
    rows = [(k, k not in wrong, 6 if k in late else 5)
            for k in IDS if k not in missing]
    if duplicate:
        rows.append(rows[0])
    return profile, rows, quality, resources

FIXTURES = {
    "A": make((2, 6, 3, 6), ("Q1",), ("Q2", "Q3")),
    "B": make((2, 5, 3, 6), ("Q1", "Q5"), ()),
    "C": make((2, 6, 4, 6), ("Q1", "Q5"), ("Q2", "Q3")),
    "D": make((6, 4, 2, 4), (), ()),
    "E": make((2, 5, 3, 6), ("Q5", "Q6"), ()),
    "F": make((2, None, 3, 6), (), (), missing=("Q8",)),
    "G": make((2, 5, 3, 6), (), (), quality="wide", resources="lean"),
    "H": make((2, 5, 3, 6), (), ("Q2", "Q3", "Q4")),
    "I": make((2, 5, 3, 6), (), (), duplicate=True),
    "J": make((2, 5, 3, 6), ("Q5", "Q6"), ("Q2", "Q3", "Q4"), missing=("Q8",)),
    "K": make((2, 5, 3, 6), (), (), missing=("Q8",)),
}

def quality(rows, subset, predicate, threshold):
    present = {key: (correct, age) for key, correct, age in rows}
    k = sum(predicate(*present[key]) for key in subset if key in present)
    upper = k + sum(key not in present for key in subset)
    status = "pass" if k >= threshold else "fail" if upper < threshold else "unknown"
    return [k, upper, status]

def summarize(fixture):
    profile, rows, a, b = fixture
    keys = [row[0] for row in rows]
    if a != b:
        return {"status": "inadmissible", "reason": "configuration_mismatch"}
    if len(keys) != len(set(keys)) or not set(keys) <= set(IDS):
        return {"status": "inadmissible", "reason": "identity_collision_or_scope"}
    q = quality(rows, IDS, lambda correct, age: correct, 6)
    h = quality(rows, HARD, lambda correct, age: correct, 3)
    t = quality(rows, IDS, lambda correct, age: age <= 5, 6)
    joint = quality(rows, IDS, lambda correct, age: correct and age <= 5, 0)
    running = 0
    slack = [2]
    for point, cost in zip(TIMES, profile):
        if cost is None or running is None:
            running = None
            slack.append(None)
        else:
            running += cost
            slack.append(2 + 3 * point - running)
    resource = ("fail" if any(s is not None and s < 0 for s in slack) else
                "unknown" if None in slack else "pass")
    statuses = [q[2], h[2], t[2], resource]
    verdict = ("fail" if "fail" in statuses else "unknown" if "unknown" in statuses else "pass")
    exact = all(lower == upper for lower, upper, _ in (q, h, t, joint))
    return {"status": verdict, "accurate": q, "hard": h, "timely": t,
            "correct_and_timely": joint[:2], "slack": slack,
            "resource": resource, "total": running,
            "rankable": verdict == "pass" and exact}

def dominates(a, b):
    av = (-a["total"], a["accurate"][0], a["timely"][0])
    bv = (-b["total"], b["accurate"][0], b["timely"][0])
    return av != bv and all(i >= j for i, j in zip(av, bv))

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    cards = {key: summarize(value) for key, value in FIXTURES.items()}
    rankable = {key: value for key, value in cards.items() if value.get("rankable")}
    witnesses = {key: [other for other, a in rankable.items() if dominates(a, b)]
                 for key, b in rankable.items()}
    report = {"cards": cards, "front": [key for key, v in witnesses.items() if not v],
              "dominators": witnesses,
              "policy": "frozen-paper-v1", "observations": "synthetic-only"}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
