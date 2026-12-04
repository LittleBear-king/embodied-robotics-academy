"""Paper evidence for one narrow publication contract; not a machine model."""
import json
from pathlib import Path


def identity(v):
    if (type(v) is not list or len(v) != 5 or
            any(type(x) is not str or not x for x in v[:3]) or
            any(type(x) is not int or x < 1 for x in v[3:])):
        raise ValueError("identity")
    return tuple(v)


def assess(published, row):
    expected = identity(published)
    if set(row) != {"id", "write_before", "read_after", "publisher", "consumer",
                    "observed", "signal", "seen"}:
        raise ValueError("fields")
    if type(row["id"]) is not str or not row["id"]:
        raise ValueError("id")
    if any(type(row[k]) is not bool for k in ("write_before", "read_after")):
        raise ValueError("coverage")
    if row["publisher"] not in ("plain", "release") or row["consumer"] not in ("plain", "acquire"):
        raise ValueError("operation")
    if any(type(row[k]) is not int or row[k] not in (0, 1) for k in ("signal", "seen")):
        raise ValueError("signal")
    source = None if row["observed"] is None else identity(row["observed"])
    if source == expected and row["signal"] != row["seen"]:
        raise ValueError("source/value contradiction")
    relation = "unknown" if source is None else "match" if source == expected else "different"
    covered = {
        "write_before": row["write_before"],
        "release": row["publisher"] == "release",
        "matched_source": relation == "match",
        "acquire": row["consumer"] == "acquire",
        "read_after": row["read_after"],
    }
    missing = [edge for edge, present in covered.items() if not present]
    return dict(source=relation, same_value=row["signal"] == row["seen"],
                proof="supported" if not missing else "unresolved",
                missing=missing)


def audit(published, rows):
    out = {}
    for row in rows:
        result = assess(published, row)
        if row["id"] in out:
            raise ValueError("duplicate id")
        out[row["id"]] = result
    return out


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps(audit(data["published"], data["cards"]), sort_keys=True))
