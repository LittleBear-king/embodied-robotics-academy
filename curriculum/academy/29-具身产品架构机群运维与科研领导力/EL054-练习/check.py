from collections import Counter
from fractions import Fraction
from itertools import product


def reconcile(roster, records):
    core = {}
    for key, mode in roster:
        if not isinstance(key, str) or not key or key in core:
            raise ValueError("invalid roster key")
        if mode not in ("yes", "no", "?"):
            raise ValueError("invalid applicability")
        core[key] = mode
    statuses = {}
    for key, applicable in core.items():
        if applicable == "no":
            statuses[key] = ("not applicable", None)
        elif applicable == "?":
            statuses[key] = ("applicability unknown", None)
        elif key not in records:
            statuses[key] = ("unit missing", None)
        elif records[key] == "sealed":
            statuses[key] = ("pending", None)
        else:
            raw = records[key]
            if not isinstance(raw, tuple):
                raise ValueError("bad carrier")
            values = tuple(x for x in raw if x is not None)
            if not values:
                statuses[key] = ("item missing", None)
            elif any(type(x) is not int or not 0 <= x <= 5 for x in values):
                statuses[key] = ("invalid", None)
            elif len(set(values)) > 1:
                statuses[key] = ("conflict", None)
            else:
                statuses[key] = ("observed", values[0])
    return statuses, sorted(set(records).difference(core))


def check(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label}: {actual} != {expected}")
    print(f"{label}: {actual}")


def run():
    roster = [(f"k{i}", "yes" if i <= 7 else "no" if i <= 9 else "?")
              for i in range(1, 11)]
    records = {"k1": (0,), "k2": (2, 2), "k3": (4,), "k4": (None,),
               "k5": (1, 3), "k8": (), "k9": (), "k10": (), "orphan": (2,)}
    statuses, orphans = reconcile(roster, records)
    check("unit arrivals", len(set(records).intersection(dict(roster))), 8)
    check("orphan", orphans, ["orphan"])
    check("canonical status counts", sorted(Counter(s for s, _ in statuses.values()).items()),
          sorted({"observed": 3, "unit missing": 2, "item missing": 1, "conflict": 1,
                  "not applicable": 2, "applicability unknown": 1}.items()))
    check("zero is observed", statuses["k1"], ("observed", 0))
    check("coverage", (Fraction(3, 7), Fraction(3, 5)),
          (Fraction(sum(s == "observed" for s, _ in statuses.values()), 7),
           Fraction(sum(s == "observed" for s, _ in statuses.values()),
                    sum(key in records and mode == "yes" for key, mode in roster))))
    known = [v for s, v in statuses.values() if s == "observed"]
    worlds = [Fraction(sum(known) + sum(items), 7) for items in product(range(6), repeat=4)]
    check("enumerations", len(worlds), 1296)
    check("mean bounds", (min(worlds), max(worlds)), (Fraction(6, 7), Fraction(26, 7)))
    for raw, status in [("sealed", "pending"), ((True,), "invalid"),
                        ((6,), "invalid"), ((3, 3), "observed")]:
        check(f"alternate {raw!r}", reconcile([("k", "yes")], {"k": raw})[0]["k"][0], status)
    try:
        reconcile([("k", "yes"), ("k", "yes")], {})
    except ValueError as exc:
        check("duplicate rejected", str(exc), "invalid roster key")
    else:
        raise AssertionError("accepted duplicate roster")


if __name__ == "__main__":
    run()
