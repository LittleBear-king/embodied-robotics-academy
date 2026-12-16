"""Pure paper admission cards. No real applicant, hardware, file input, or network."""
from fractions import Fraction
from itertools import product
import sqlite3

YES, NO, UNK = "yes", "no", "unknown"
ACCEPT, REJECT, HOLD = "accept", "reject", "hold"
TRUTH = (YES, NO, UNK)
DECISIONS = (ACCEPT, REJECT, HOLD)
FIXTURE = (
    (YES, ACCEPT), (YES, ACCEPT), (YES, REJECT), (YES, HOLD),
    (NO, ACCEPT), (NO, REJECT), (NO, REJECT), (NO, HOLD),
    (UNK, ACCEPT), (UNK, REJECT), (UNK, HOLD), (UNK, HOLD),
)


def ensure(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def python_grid(rows):
    return {(t, d): rows.count((t, d)) for t in TRUTH for d in DECISIONS}


def sql_grid(rows):
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE cards(t TEXT CHECK(t IN ('yes','no','unknown')), "
                   "d TEXT CHECK(d IN ('accept','reject','hold')))")
        db.executemany("INSERT INTO cards VALUES (?,?)", rows)
        result = {tuple(k): n for *k, n in
                  db.execute("SELECT t,d,COUNT(*) FROM cards GROUP BY t,d")}
    return {(t, d): result.get((t, d), 0) for t in TRUTH for d in DECISIONS}


def ratio(a, b):
    return Fraction(a, b) if b else None


def adverse(grid, truth, decision, decided_only=False):
    cols = DECISIONS[:2] if decided_only else DECISIONS
    return ratio(grid[(truth, decision)], sum(grid[truth, d] for d in cols))


def identified_bounds(grid, truth, decision):
    failures = grid[truth, decision]
    known = sum(grid[truth, d] for d in DECISIONS)
    unknown_at = grid[UNK, decision]
    unknown_other = sum(grid[UNK, d] for d in DECISIONS if d != decision)
    if known == 0:
        # Without known target cards some completions have undefined denominator.
        raise ValueError("conditional bounds need known target cards in this exercise")
    return (Fraction(failures, known + unknown_other),
            Fraction(failures + unknown_at, known + unknown_at))


def completed_bounds(rows, truth, decision):
    unknowns = sum(t == UNK for t, _ in rows)
    observed = []
    for replacements in product((YES, NO), repeat=unknowns):
        it = iter(replacements)
        completed = tuple((next(it) if t == UNK else t, d) for t, d in rows)
        rate = adverse(python_grid(completed), truth, decision)
        if rate is not None:
            observed.append(rate)
    return min(observed), max(observed)


g = python_grid(FIXTURE)
ensure(g == sql_grid(FIXTURE), "independent cross-tabulation")
ensure(tuple(tuple(g[t, d] for d in DECISIONS) for t in TRUTH) ==
       ((2, 1, 1), (1, 2, 1), (1, 1, 2)), "fixed truth-action anchors")
ensure(sum(g.values()) == len(FIXTURE), "denominator conservation")
ensure(sum(g[t, d] for t in TRUTH for d in DECISIONS[:2]) == 8, "decision coverage")
for t, d in ((NO, ACCEPT), (YES, REJECT)):
    ensure(adverse(g, t, d) == Fraction(1, 4), "known-truth full row")
    ensure(adverse(g, t, d, True) == Fraction(1, 3), "known-truth decided only")
    bounds = identified_bounds(g, t, d)
    ensure(bounds == completed_bounds(FIXTURE, t, d) == (Fraction(1, 7), Fraction(2, 5)),
           "closed-form bounds versus 16 completions")
    print(f"truth={t}, action={d}: full=1/4, decided=1/3, completed=[{bounds[0]},{bounds[1]}]")

hold_only = ((YES, HOLD), (NO, HOLD))
h = python_grid(hold_only)
ensure(h == sql_grid(hold_only), "hold-only twin cross-tab")
ensure(adverse(h, NO, ACCEPT) == 0 and adverse(h, NO, ACCEPT, True) is None,
       "zero decision denominator is not zero risk")
ensure(adverse(python_grid(()), NO, ACCEPT) is None, "empty reference denominator")
print("known 8/12, decided 8/12, completed worlds 16; hold-only decided rate UNDEFINED")
