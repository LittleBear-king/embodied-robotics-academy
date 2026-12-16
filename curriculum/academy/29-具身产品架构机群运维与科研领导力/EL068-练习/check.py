from itertools import product

ROWS = {"short-note": (4, 5), "mid": (6, 1), "long": (7, 0)}

def tally(q, r):
    if min(q, r) < 0:
        raise ValueError("invalid paper units")
    return 9 + 2*q + r + 4*(q >= 6)

def envelope(rows):
    if not rows or any(q is None or r is None for q, r in rows):
        return None
    values = [tally(q,r) for q,r in rows]
    return min(values), max(values)

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("paired-results", [tally(*row) for row in ROWS.values()], [22,26,27])
check("paired-envelope", envelope(list(ROWS.values())), (22,27))
check("independent-box", envelope(list(product(range(4,8),range(6)))), (17,32))
check("just-below-step", tally(5,1), 20)
check("at-step", tally(6,1), 26)
check("unknown-not-zero", envelope([(4,5),(None,0)]), None)
check("empty", envelope([]), None)
check("known-subset", envelope([ROWS["short-note"]]), (22,22))
check("outside-stated-frame", (5,1) not in ROWS.values(), True)
try:
    tally(-1,0)
except ValueError:
    print("negative quantity rejected")
else:
    raise RuntimeError("negative quantity accepted")
