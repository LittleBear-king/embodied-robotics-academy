"""Offline evidence bounds for a fabricated finite batch."""
import json
from pathlib import Path


def ids(items):
    if type(items) is not list or any(type(i) is not str or not i for i in items):
        raise ValueError("identifiers")
    out = set(items)
    if len(out) != len(items):
        raise ValueError("duplicate")
    return out


def assess(row):
    fields = ("planned", "logged", "proved_done", "proved_drop", "proved_pending")
    if set(row) != set(fields) | {"name", "record_complete", "peak", "capacity"}:
        raise ValueError("fields")
    if type(row["name"]) is not str or not row["name"]:
        raise ValueError("name")
    capacity, peak, complete = (row[k] for k in ("capacity", "peak", "record_complete"))
    if type(capacity) is not int or capacity < 1:
        raise ValueError("capacity")
    if peak is not None and (type(peak) is not int or not 0 <= peak <= capacity):
        raise ValueError("peak")
    if type(complete) is not bool:
        raise ValueError("coverage")
    population, logged, witness, drop, pending = (ids(row[k]) for k in fields)
    done = logged | witness
    if not population or (done | drop | pending) - population:
        raise ValueError("population")
    if (done & (drop | pending)) or (drop & pending):
        raise ValueError("status clash")
    certain_missing = witness - logged
    if complete and certain_missing:
        raise ValueError("contradictory coverage")
    unknown = population - (done | drop | pending)
    d, x, p, u, m = map(len, (done, drop, pending, unknown, certain_missing))
    return {
        "done": [d, d if complete else d + u],
        "drop": [x, x + u],
        "pending": [p, p + u],
        "missing_done_log": [m, m if complete else m + u],
        "unknown": sorted(unknown),
        "sample_full": None if peak is None else peak == capacity,
    }


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["name"] in result:
            raise ValueError("duplicate card")
        result[row["name"]] = out
    return result


if __name__ == "__main__":
    path = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(path.read_text(encoding="utf-8"))), sort_keys=True))
