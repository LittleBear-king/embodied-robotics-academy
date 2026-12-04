"""Synthetic citation cards only; not a source resolver or authenticity check."""
from pathlib import Path
import json

FIELDS = ("version", "path", "digest", "anchor", "kind", "scope", "claim")
LABEL = {frozenset((True, False)): "unproven", frozenset((True,)): "support",
         frozenset((False,)): "refute", frozenset(): "conflict"}


def check_shape(row, fields):
    if (not isinstance(row, dict) or set(row) != set(fields)
            or any(type(v) is not str or not v for v in row.values())):
        raise ValueError("invalid card shape")


def review(target, rows):
    check_shape(target, FIELDS)
    remaining = {True, False}
    accepted, rejected = [], {}
    for i, row in enumerate(rows, 1):
        check_shape(row, (*FIELDS, "polarity"))
        p = row["polarity"]
        if p not in ("+", "-"):
            raise ValueError("invalid polarity")
        mismatch = [k for k in FIELDS if row[k] != target[k]]
        if mismatch:
            rejected[i] = mismatch
        else:
            accepted.append(i)
            remaining.intersection_update({p == "+"})
    return dict(status=LABEL[frozenset(remaining)], accepted=accepted, rejected=rejected)


def main():
    pack = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    target = pack["target"]
    for case in pack["cases"]:
        try:
            report = review(target, [{**target, **delta} for delta in case["rows"]])
        except ValueError as exc:
            report = dict(status="invalid", reason=str(exc))
        print(json.dumps(dict(name=case["name"], **report), sort_keys=True))


if __name__ == "__main__":
    main()
