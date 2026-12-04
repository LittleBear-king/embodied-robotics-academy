import json
from pathlib import Path


def review(c, r):
    binding = (r.get("generation"), r.get("thread"))
    if None in binding:
        return "missing-binding", None, None, None
    if binding != (c["generation"], c["thread"]):
        return "wrong-binding", None, None, None
    deltas = {}
    for field in ("elapsed", "cpu"):
        observed = r.get(field)
        if observed is None or observed.get("ends") is None:
            return "missing-" + field, None, None, None
        if c[field] != observed.get("domain"):
            return "wrong-domain-" + field, None, None, None
        start, stop = observed["ends"]
        if stop < start:
            return "reversed-" + field, None, None, None
        deltas[field] = stop - start
    e, cpu = deltas["elapsed"], deltas["cpu"]
    if cpu > e:
        return "inconsistent", None, None, None
    return ("cpu-over" if cpu > c["budget"] else "cpu-within"), e, cpu, e - cpu


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    case = load()
    for mode, delta in case["modes"].items():
        row = dict(case["baseline"], **delta)
        result, elapsed, cpu, residual = review(case["contract"], row)
        first, last = row["civil"]
        print(f"{mode}: {result} elapsed={elapsed} cpu={cpu} residual={residual} civil-delta={last-first}")
