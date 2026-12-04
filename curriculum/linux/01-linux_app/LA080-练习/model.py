from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json


def equals(expected, observed):
    if observed is None:
        return None
    return expected == observed


def fingerprint(value):
    return None if value is None else sha256(value.encode("utf-8")).hexdigest()


def memory_counts(maps):
    if maps is None:
        return None
    a, b = set(maps["parent"]), set(maps["child"])
    shared = len(a & b)
    return {
        "unique": len(a | b),
        "rss": [len(a), len(b)],
        "pss": [str(Fraction(len(role)) - Fraction(shared, 2)) for role in (a, b)],
        "private": [len(a - b), len(b - a)],
    }


def inspect(c, row):
    counts = memory_counts(row.get("maps"))
    shelves = row.get("shelves")
    edges = row.get("edges")
    virtual, holes = row.get("virtual"), row.get("holes")
    values = (
        ("target", equals(c["target"], row.get("target"))),
        ("batch", equals(c["batch"], row.get("batch"))),
        ("runtime", equals(fingerprint(c["runtime"]), fingerprint(row.get("runtime")))),
        ("interpreter", equals(c["interpreter"], row.get("interpreter"))),
        ("dependencies", None if shelves is None or edges is None else
         edges == {"app": ["codec"], "codec": ["clock"]} and
         all(child in shelves.get(owner, []) for owner, deps in edges.items() for child in deps)),
        ("abi", equals(c["abi"], row.get("abi"))),
        ("warmup", equals(7, row.get("warmup"))),
        ("virtual", None if virtual is None else virtual <= c["pages"]),
        ("resident", None if counts is None else counts["unique"] <= c["budget"]),
        ("contiguous", None if holes is None else max(holes, default=0) >= c["reserve"]),
        ("notes", equals(fingerprint(c["notes"]), fingerprint(row.get("notes")))),
    )
    failed = [key for key, ok in values if ok is False]
    missing = [key for key, ok in values if ok is None]
    status = "reject" if failed else ("hold" if missing else "paper-accept")
    return status, failed, missing, counts


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    case = load()
    for mode, changes in case["modes"].items():
        status, failed, missing, memory = inspect(case["contract"], dict(case["base"], **changes))
        print(f"{mode}: {status} failed={failed} missing={missing} memory={memory}")
