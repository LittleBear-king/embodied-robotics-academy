"""Paper-only contract; no locks, threads, time probes, or actual deadlocks."""
import json
from pathlib import Path


def assess(row):
    if set(row) != {"id", "policy", "context", "owner", "hold", "inside", "may_sleep", "budget"}:
        raise ValueError("fields")
    if type(row["id"]) is not str or not row["id"]:
        raise ValueError("identity")
    p, c, o = row["policy"], row["context"], row["owner"]
    delay, inside, budget = (row[k] for k in ("hold", "inside", "budget"))
    if p not in ("park", "spin") or c not in ("task", "atomic") or o not in (
            "free", "independent", "needs_return", "self"):
        raise ValueError("policy")
    if (any(type(v) is not int for v in (delay, inside, budget))
            or delay < 0 or budget < 0 or inside < 1 or (delay == 0) != (o == "free")):
        raise ValueError("window")
    if type(row["may_sleep"]) is not bool:
        raise ValueError("may_sleep")
    out = dict(state=None, elapsed=None, busy_wait=None, parked_wait=None)
    if (p == "park" and c != "task") or (p == "spin" and row["may_sleep"]):
        return out | {"state": "context_forbidden"}
    if o == "self":
        return out | {"state": "recursive_forbidden"}
    if o == "needs_return":
        return out | {"state": "cycle"}
    elapsed = delay + inside
    return dict(state="within" if elapsed <= budget else "late", elapsed=elapsed,
                busy_wait=delay if p == "spin" else 0, parked_wait=delay if p == "park" else 0)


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
    print(json.dumps(audit(rows), sort_keys=True))
