from collections import Counter
from fractions import Fraction
from itertools import product

GEN = "one"
IDS = tuple("ABCDEFGH")

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def convert(row):
    if row is None:
        return "NO-ROW", None, 0
    version, supply, endpoint, raw = row
    if version not in (1, 2):
        return "VERSION", None, 1
    if supply != "yes":
        return {"none": "NO-SUPPORT", "empty": "NO-VALUE", "?": "CAPABILITY"}[supply], None, 1
    if endpoint != "ready":
        return "SCOPE", None, 1
    if type(raw) is not int or raw < 0:
        return "VALUE", None, 1
    return "FULL", Fraction(raw, version), 3 if version == 1 else 4

def audit(rows):
    matching = {}
    for generation, i, r in rows:
        if generation != GEN:
            continue
        need(i in IDS and i not in matching, "bad identity")
        matching[i] = r
    out = {i: convert(matching.get(i)) for i in IDS}
    return out, Counter(t[0] for t in out.values()), len(IDS) + sum(t[2] for t in out.values())

def oracle(row):
    if row is None:
        return "NO-ROW", None, 0
    v, availability, location, x = row
    for key, name in [("none", "NO-SUPPORT"), ("empty", "NO-VALUE"), ("?", "CAPABILITY")]:
        if v in {1, 2} and availability == key:
            return name, None, 1
    if v not in {1, 2}:
        return "VERSION", None, 1
    eligible = location == "ready" and isinstance(x, int) and not isinstance(x, bool) and x >= 0
    if eligible:
        mirror = {1: (1, 3), 2: (Fraction(1, 2), 4)}
        scale, cost = mirror[v]
        return "FULL", x * scale, cost
    return ("VALUE" if location == "ready" else "SCOPE"), None, 1

def main():
    old = [(GEN, i, (1, "yes", "ready", x)) for i, x in zip(IDS, (0, 2, 2, 0, 1, 1, 1, 3))]
    new = [(GEN, i, (2,) + x) for i, x in zip(IDS, (
        ("yes", "ready", 0), ("yes", "ready", 4), ("yes", "merge", 4),
        ("empty", "ready", 0), ("none", "ready", 2),
        ("?", "ready", 2), ("yes", "ready", True),
    ))]
    a, ac, ca = audit(old)
    b, bc, cb = audit(new)
    checks = [
        ac == {"FULL": 8} and ca == 32,
        bc == {"FULL": 2, "SCOPE": 1, "NO-VALUE": 1, "NO-SUPPORT": 1, "CAPABILITY": 1, "VALUE": 1, "NO-ROW": 1} and cb == 21,
        a["A"][1] == b["A"][1] == 0 and a["B"][1] == b["B"][1] == 2,
        b["C"][:2] == ("SCOPE", None) and b["D"][:2] == ("NO-VALUE", None),
        convert((2, "yes", "ready", 3))[1] == Fraction(3, 2),
        convert((3, "yes", "ready", 4)) == ("VERSION", None, 1),
        audit(new + [("old", "H", (1, "yes", "ready", 3))])[0] == b,
        audit(list(reversed(new)))[0] == b,
    ]
    need(all(checks), "fixed contrast")
    try:
        audit(new + [new[0]])
    except RuntimeError as e:
        need(str(e) == "bad identity", e)
    else:
        raise RuntimeError("duplicate accepted")
    total = 0
    for row in product((1, 2, 3), ("yes", "none", "empty", "?"), ("ready", "merge", "?"), (0, 1, 3, -1, True, None)):
        need(convert(row) == oracle(row), row)
        total += 1
    need(convert(None) == oracle(None), "no row")
    print("same roster 8; carrier rows old/new 8/7; FULL 8/2; A=0 B=2; C=SCOPE D=NO-VALUE; costs 32/21")
    print(f"9 fixed checks; {total + 1} independent conversion comparisons; synthetic only")

if __name__ == "__main__":
    main()
