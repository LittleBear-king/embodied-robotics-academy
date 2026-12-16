from fractions import Fraction

CARDS = (("fir", 5, 2, True), ("reed", 6, 3, True), ("lotus", 4, 2, False))

def recalc(cards):
    keys = {r[0] for r in cards}
    if len(keys) != len(cards) or keys != {"fir", "reed", "lotus"}:
        raise ValueError("wrong fixture")
    pairs = [(name, a-b) for name, a, b, paired in cards if paired]
    return tuple(sorted(pairs)), Fraction(sum(diff for _, diff in pairs), len(pairs))

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

reference = ((("fir", 3), ("reed", 3)), Fraction(3))
check("frozen", recalc(CARDS), reference)
check("order-is-not-data", recalc(CARDS[::-1]), reference)
check("unpaired-is-excluded", recalc(CARDS[:-1] + (("lotus",  40, 2, False),)), reference)
check("wrong-eligibility", recalc(CARDS[:-1] + (("lotus", 4, 2, True),))[1], Fraction(8, 3))
cancel = (("fir", 6, 2, True), ("reed", 5, 3, True), CARDS[-1])
check("same-mean-not-row-match", recalc(cancel)[1] == reference[1], True)
check("row-witness-catches-cancellation", recalc(cancel)[0] == reference[0], False)
check("direction-is-declared", recalc(tuple((k, b, a, p) for k, a, b, p in CARDS))[1], -3)
for invalid in (CARDS[:2], CARDS[:2] + (CARDS[0],)):
    try:
        recalc(invalid)
    except ValueError:
        print("invalid identity set rejected")
    else:
        raise RuntimeError("invalid fixture accepted")
