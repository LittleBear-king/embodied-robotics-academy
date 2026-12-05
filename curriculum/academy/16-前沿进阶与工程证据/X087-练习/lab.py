"""Fixed paper artifacts only."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from json import dumps
from pathlib import Path

ROSTER = frozenset("abcd")
CASES = (
    ("intact", True, "v1", (("a",1),("b",1),("c",1),("d",0)), True, True),
    ("three_abandoned", True, "v1", (("a",1),), True, True),
    ("two_definite_failures", True, "v1", (("a",1),("b",0),("c",0)), True, True),
    ("threshold_at_upper", True, "v1", (("a",1),("b",0),("c",1)), True, True),
    ("same_bytes_wrong_oracle", True, "v1", (("a",1),("b",1),("c",1),("d",0)), True, False),
    ("threshold_shift", True, "v2", (("a",1),("b",1),("c",1),("d",0)), True, True),
    ("unavailable", False, "v1", (), False, False),
    ("looks_successful_but_unexecuted", True, "v1", (("a",1),("b",1),("c",1),("d",0)), False, False),
    ("duplicate", True, "v1", (("a",1),("a",1),("c",1)), True, True),
    ("orphan", True, "v1", (("a",1),("z",1),("c",1)), True, True),
    ("bool_not_grade", True, "v1", (("a",True),), True, True),
)

def evaluate(case):
    name, available, contract, rows, replay, independent = case
    result = {"name": name, "available": available, "replay_matched": replay,
              "status": None, "interval": None}
    if not available:
        result["status"] = "artifact_missing"
    elif contract != "v1":
        result["status"] = "scope_mismatch"
    elif not replay:
        result["status"] = "not_replayed"
    elif not independent:
        result["status"] = "oracle_disagreement"
    else:
        grades = {}
        for key, value in rows:
            if key not in ROSTER or key in grades or type(value) is not int or value not in (0,1):
                result["status"] = "invalid_card"
                return result
            grades[key] = value
        lo = Q(sum(grades.values()), len(ROSTER))
        hi = lo + Q(len(ROSTER)-len(grades), len(ROSTER))
        result["interval"] = [str(lo), str(hi)]
        result["status"] = "supported" if lo >= Q(3,4) else "contradicted" if hi < Q(3,4) else "unresolved"
    return result

def whole():
    cases = [evaluate(row) for row in CASES]
    hist = Counter(c["status"] for c in cases)
    primary = {c["name"]:c for c in cases}
    shuffled = [evaluate((name,a,b,tuple(reversed(rows)),c,d)) for name,a,b,rows,c,d in reversed(CASES)]
    if {c["name"]:c for c in shuffled} != primary:
        raise RuntimeError("order dependence")
    return {"cards": cases, "histogram": dict(hist)}

def main():
    p = ArgumentParser()
    p.add_argument("--new-dir", type=Path, required=True)
    a = p.parse_args()
    report = whole()
    a.new_dir.mkdir()
    (a.new_dir / "report.json").write_text(dumps(report,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__ == "__main__":
    main()
