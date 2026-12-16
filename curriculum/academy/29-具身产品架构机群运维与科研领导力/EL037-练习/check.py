WINDOW = range(12)
WORK = ((1, 5), (3, 7), (9, 11))
CLOSED = ((2, 6), (5, 8), (13, 15))

def ticks(intervals, window=WINDOW):
    for start, end in intervals:
        if end < start:
            raise ValueError("inverted interval")
    return {t for t in window if any(start <= t < end for start, end in intervals)}

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: expected {expected}, got {got}")
    print(f"{label}: {got}")

work, closed = ticks(WORK), ticks(CLOSED)
check("effort", sum(b - a for a, b in WORK), 10)
check("work-union", len(work), 8)
check("closure-union", len(closed), 6)
check("both", len(work & closed), 5)
check("work-only", len(work - closed), 3)
check("closure-only", len(closed - work), 1)
check("neither", len(set(WINDOW) - work - closed), 3)
check("adjacent", sorted(ticks(((0, 2), (2, 3)))), [0, 1, 2])
check("outside-and-empty", ticks(((12, 14), (8, 8))), set())
try:
    ticks(((3, 2),))
except ValueError:
    print("inverted rejected")
else:
    raise RuntimeError("inverted accepted")
