import json
from pathlib import Path


def decide(row):
    if type(row) is not dict:
        raise ValueError("card structure")
    if not {"scope","anchor","count"} <= set(row) <= {"scope","anchor","count","note"}:
        raise ValueError("card structure")
    scope, anchor = row["scope"], row["anchor"]
    if scope not in ("valid","unknown","denied") or anchor not in ("valid","unknown","denied"):
        raise ValueError("gate state")
    report = {"scope":scope, "anchor":"blocked", "count":"blocked",
              "published_band":None, "permits_real_action":False}
    if scope != "valid":
        return report
    report["anchor"] = anchor
    if anchor != "valid":
        return report
    count = row["count"]
    if count is None:
        report["count"] = "missing"
        return report
    if type(count) is not list or len(count) != 2 or any(type(j) is not int or j < 0 for j in count):
        report["count"] = "invalid"
        return report
    n, late = count
    if late > n:
        report["count"] = "invalid"
    elif n == 0:
        report["count"] = "no-denominator"
    else:
        report["count"] = "valid"
        report["published_band"] = "at-most-quarter" if 4*late <= n else "over-quarter"
    return report


if __name__ == "__main__":
    rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    print(json.dumps([decide(r) for r in rows], sort_keys=True, indent=2))
