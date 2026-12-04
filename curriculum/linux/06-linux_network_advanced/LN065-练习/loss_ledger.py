from collections import Counter
from fractions import Fraction
from itertools import product

LABELS = "SKIP ENTRY WITHDRAW END PENDING ADOPT UNKNOWN".split()
# A record status is its strongest authenticated witness.
WITNESSES = ("skip", "entry", "withdraw", "end", "pending", "adopt", None)
GEN = "paper-one"
IDS = tuple("ABCDEFGH")

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def audit(roster, rows):
    ledger = {}
    for generation, identity, witness in rows:
        if generation != GEN:
            continue
        need(identity in roster and identity not in ledger, "invalid identity")
        need(witness in WITNESSES[:-1], "invalid witness")
        ledger[identity] = witness
    return {i: LABELS[WITNESSES.index(ledger.get(i))] for i in roster}

def summary(result):
    counts = Counter(result.values())
    if not result:
        return counts, None
    low = counts["ENTRY"] + counts["END"]
    return counts, (Fraction(low, len(result)),
                    Fraction(low + counts["UNKNOWN"], len(result)))

def rows_for(ids, states):
    return [(GEN, i, w) for i, w in zip(ids, states) if w is not None]

def attempt(rows, expected):
    try:
        audit(IDS, rows)
    except RuntimeError as exc:
        need(str(exc) == expected, str(exc))
    else:
        raise RuntimeError("expected refusal")

def main():
    base = rows_for(IDS, ("adopt", "adopt", "skip", "entry", "withdraw", "end", "pending", None))
    twin = rows_for(IDS, ("adopt", "adopt", "entry", "skip", "end", "withdraw", "pending", None))
    a, b = audit(IDS, base), audit(IDS, twin)
    checks = [
        summary(a) == summary(b) and a != b,
        [i for i in a if a[i] == b[i] == "ADOPT"] == list("AB"),
        summary(a)[1] == (Fraction(1, 4), Fraction(3, 8)),
        audit(IDS, reversed(base)) == a,
        audit(IDS, base + [("old", "H", "adopt")]) == a,
        audit(IDS, [r for r in base if r[1] != "D"])["D"] == "UNKNOWN",
        summary(audit((), []))[1] is None,
    ]
    need(all(checks), "fixed contrast")
    attempt(base + [base[0]], "invalid identity")
    attempt(base + [(GEN, "Z", "adopt")], "invalid identity")
    attempt(base + [(GEN, "H", "invented")], "invalid witness")
    total = 0
    for states in product(WITNESSES, repeat=5):
        ids = IDS[:5]
        observed = audit(ids, rows_for(ids, states))
        counts, bound = summary(observed)
        # Oracle: enumerate possible binary loss completions of missing witnesses.
        outcomes = set()
        for choices in product((0, 1), repeat=states.count(None)):
            outcomes.add(Fraction(states.count("entry") + states.count("end") + sum(choices), len(ids)))
        need(bound == (min(outcomes), max(outcomes)), states)
        need(sum(counts.values()) == len(ids), states)
        total += 1
    print("worlds visible AB/AB; D ENTRY/SKIP; H UNKNOWN; known accidental loss 2; bound 1/4..3/8")
    print(f"10 fixed checks; {total} independent completion comparisons; synthetic only")

if __name__ == "__main__":
    main()
