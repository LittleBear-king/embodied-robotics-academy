"""Hard-coded paired baseline review. No observed machine or service inputs."""
import argparse
import json
from collections import Counter
from itertools import product

# Work, endpoint, shared measurement arrangement, product, nominal, hard radius.
def ticket(work, nominal, endpoint="finished", witness="paired-v1", product_id="accepted"):
    return (work, endpoint, witness, product_id, nominal, 1)


PAIRS = (
    ("A", ticket(4, 100), ticket(4, 103), "written"),
    ("B", ticket(4, 100), ticket(4, 106), "written"),
    ("C", ticket(8, 200), ticket(8, 211), "written"),
    ("D", ticket(8, 200), ticket(7, 180), "written"),
    ("E", ticket(4, 100), None, "not-planned-to-run-after-stop"),
    ("F", ticket(4, 100), ticket(4, 98, endpoint="acked"), "written"),
    ("G", ticket(4, 100), ticket(4, 102, witness="different"), "written"),
    ("H", ticket(4, 100), ticket(4, 99, product_id="partial-output"), "written"),
)


def limits(b, c, rb, rc):
    if min(b, c, rb, rc) < 0 or min(b-rb, c-rc) < 0:
        raise ValueError("invalid time certificate")
    return (c-rc-(b+rb), c+rc-(b-rb))


def gate(row, bound=5):
    _, base, candidate, evidence = row
    if candidate is None:
        return ("not-run" if evidence == "not-planned-to-run-after-stop" else "unknown"), None
    for i, reason in enumerate(("work-mismatch", "endpoint-mismatch",
                                "witness-mismatch", "quality-mismatch")):
        if base[i] != candidate[i]:
            return reason, None
    lo, hi = limits(base[4], candidate[4], base[5], candidate[5])
    return ("pass" if hi <= bound else "fail" if lo > bound else "inconclusive"), (lo, hi)


def ledger(rows):
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError("duplicate pair")
    pairs = {r[0]: gate(r) for r in rows}
    return {"pairs": pairs, "counts": dict(Counter(s for s, _ in pairs.values())),
            "planned": len(pairs), "qualified": sum(v is not None for _, v in pairs.values())}


def require(condition, label):
    if not condition:
        raise SystemExit(label)


def report():
    r = ledger(PAIRS)
    require(r["pairs"] == {"A":("pass",(1,5)), "B":("inconclusive",(4,8)),
                           "C":("fail",(9,13)), "D":("work-mismatch",None),
                           "E":("not-run",None), "F":("endpoint-mismatch",None),
                           "G":("witness-mismatch",None), "H":("quality-mismatch",None)},
            "golden pairing")
    require(r["planned"] == 8 and r["qualified"] == 3, "denominator")
    require(ledger(tuple(reversed(PAIRS))) == r, "order")
    require(gate(("Z",ticket(4,100),None,"no-evidence")) == ("unknown",None),
            "silence must not become no-run")
    try:
        ledger(PAIRS + (PAIRS[0],))
    except ValueError:
        pass
    else:
        raise SystemExit("duplicate pair")
    grid = 0
    for b, c, rb, rc in product(range(8, 13), range(8, 13), range(3), range(3)):
        brute = [j-i for i in range(b-rb,b+rb+1) for j in range(c-rc,c+rc+1)]
        require(limits(b,c,rb,rc)==(min(brute),max(brute)), "independent grid")
        grid += 1
    require(grid == 225, "grid total")
    return {**r, "threshold": 5, "grid": grid, "groups": 6}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
