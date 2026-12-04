import json
from pathlib import Path


def classify(ops, capacity):
    live = 0
    for value in ops:
        if type(value) is not int or value not in (-1, 0, 1):
            return "shape"
        if live + value < 0:
            return "order"
        if live + value > capacity:
            return "capacity"
        live += value
    return "ok"


def review(cases, observations):
    groups, missing, mismatched = {}, [], []
    names = [row["id"] for row in cases]
    if len(names) != len(set(names)) or set(observations) - set(names):
        return "bad-scope", {}, [], []
    for case in cases:
        name, group = case["id"], case["group"]
        counts = groups.setdefault(group, {})
        if name not in observations or observations[name] is None:
            missing.append(name)
            continue
        outcome = observations[name]
        counts[outcome] = counts.get(outcome, 0) + 1
        if outcome != case["expected"]:
            mismatched.append(name)
    return ("reject" if mismatched else "hold" if missing else "paper-pass"), groups, mismatched, missing


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    for mode, inputs in d["modes"].items():
        results = {r["id"]: classify(inputs.get(r["id"], r["input"]), d["capacity"]) for r in d["cases"]}
        status, groups, mismatched, missing = review(d["cases"], results)
        non_ok = sum(x != "ok" for x in results.values())
        print(f"{mode}: {status}; compared={len(results)} non-ok={non_ok} groups={groups} mismatch={mismatched} missing={missing}")
