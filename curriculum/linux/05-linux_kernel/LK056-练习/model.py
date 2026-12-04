"""Offline teaching data only; no real kernel or time."""
import json
from pathlib import Path


def assess(row):
    if set(row) != {"id", "source", "start", "wait", "seal", "deadline", "route"}:
        raise ValueError("fields")
    if not isinstance(row["id"], str) or not row["id"]:
        raise ValueError("id")
    if row["route"] not in ("bh", "thread"):
        raise ValueError("route")
    for field in ("source", "start", "wait", "seal", "deadline"):
        n = row[field]
        if n is None and field in ("start", "wait"):
            continue
        if type(n) is not int or n < 0:
            raise ValueError(field)
    if row["seal"] == 0 or row["deadline"] < row["source"]:
        raise ValueError("window")
    if row["start"] is not None and row["start"] < row["source"]:
        raise ValueError("start before source")
    if row["route"] == "bh" and row["wait"] is not None:
        return {"state": "forbidden", "end": None}
    if row["start"] is None:
        return {"state": "unresolved", "end": None}
    finish = row["start"] + (row["wait"] or 0) + row["seal"]
    return {"state": "ok" if finish <= row["deadline"] else "late", "end": finish}


def audit(rows):
    result = {}
    for row in rows:
        out = assess(row)
        if row["id"] in result:
            raise ValueError("duplicate id")
        result[row["id"]] = out
    return result


if __name__ == "__main__":
    p = Path(__file__).with_name("cases.json")
    print(json.dumps(audit(json.loads(p.read_text(encoding="utf-8"))),
                     ensure_ascii=False, sort_keys=True))
