"""Two fictional sites and four strata; no manufacturing process or real equivalence approval."""
from fractions import Fraction as F
from itertools import product

BLOCKS = tuple(product(("P1", "P2"), ("M1", "M2")))
LIMIT = F(2)  # Artificial prespecified symmetric comparison band only.


def comparison(left, right, method_pair):
    if left is None or right is None or method_pair is None:
        return "UNKNOWN", None
    if tuple(method_pair) != ("paper-common", "paper-common"):
        return "METHOD_SCOPE_MISMATCH", None
    if set(left) != set(BLOCKS) or set(right) != set(BLOCKS):
        return "INCOMPLETE_STRATA", None
    if any(v is None for v in (*left.values(), *right.values())):
        return "UNKNOWN", None
    d = {b: right[b]-left[b] for b in BLOCKS}
    outside = tuple(b for b in BLOCKS if not -LIMIT <= d[b] <= LIMIT)
    return ("STRATIFIED_WITNESS" if outside else "NO_WITNESS_IN_PAPER_SCOPE",
            (d, outside, sum(d.values()) / F(len(d))))


def verify():
    left = dict(zip(BLOCKS, map(F, (10, 20, 30, 40)), strict=True))
    right = dict(zip(BLOCKS, map(F, (11, 23, 27, 39)), strict=True))
    status, (diffs, witnesses, pooled) = comparison(left, right, ("paper-common", "paper-common"))
    assert status == "STRATIFIED_WITNESS"
    assert tuple(diffs.values()) == (1, 3, -3, -1)
    assert witnesses == (("P1", "M2"), ("P2", "M1"))
    # Independent arithmetic totals alone show zero, and do not detect either witness.
    assert pooled == F((11+23+27+39)-(10+20+30+40), 4) == 0
    assert comparison(left, {k: v+2 for k, v in left.items()}, ("paper-common",)*2)[0] == "NO_WITNESS_IN_PAPER_SCOPE"
    assert comparison(left, right, ("paper-common", "other")) == ("METHOD_SCOPE_MISMATCH", None)
    assert comparison(left, {k: v for k, v in right.items() if k!=BLOCKS[0]}, ("paper-common",)*2) == ("INCOMPLETE_STRATA", None)
    assert comparison(left, right | {BLOCKS[0]: None}, ("paper-common",)*2) == ("UNKNOWN", None)
    print("PASS: independent totals cancel, four matched strata expose two witnesses, exact boundary and missing/method refusal")
    print("Paper sites and values only; no true process transfer, staff, materials, measurement or release.")


if __name__ == "__main__":
    verify()
