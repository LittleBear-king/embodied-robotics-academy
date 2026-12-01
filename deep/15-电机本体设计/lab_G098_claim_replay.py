"""Fictional public-style lesson data, not a lookup or real paper/measurement."""
from csv import DictReader
from fractions import Fraction as F
from pathlib import Path

FILE = Path(__file__).with_name("data_G098_fictional_paper.csv")
CASES = ("left", "middle", "right")


def read_fixture():
    with FILE.open(encoding="utf-8", newline="") as stream:
        rows = list(DictReader(stream))
    data = {}
    for row in rows:
        key = (row["protocol"], row["case"], row["object"], row["proxy"])
        if key in data:
            raise ValueError("duplicate fictional row")
        data[key] = F(row["value"]) if row["coverage"] == "complete" and row["value"] else None
    return data


def matched(data, proxy, cases):
    rows = [(data.get(("paper-r1", c, "A", proxy)), data.get(("paper-r1", c, "B", proxy)))
            for c in cases]
    if any(a is None or b is None for a, b in rows):
        return None
    return tuple(b-a for a, b in rows)


def verify():
    data = read_fixture()
    diff = matched(data, "loss-proxy", CASES)
    assert diff == (-2, -2, 3)
    pooled = sum(diff) / len(diff)
    # Independently sourced synthetic notebook totals, not using matched differences.
    assert pooled == F(59-60, 3) == F(-1, 3)
    assert sum(x < 0 for x in diff) == 2
    witnesses = tuple(k for k, d in zip(CASES, diff, strict=True) if d >= 0)
    assert witnesses == ("right",)
    assert matched(data, "side-proxy", ("left",)) is None
    print("REPRODUCED IN FIXTURE: equal-case mean B-A = -1/3; lower in 2 of 3 cases")
    print("NOT REPRODUCED IN FIXTURE: B lower in every case, witness right +3")
    print("UNKNOWN: secondary proxy has no comparable observation")
    print("PASS: fictional provenance, independent totals and preserved negative result")


if __name__ == "__main__":
    verify()
