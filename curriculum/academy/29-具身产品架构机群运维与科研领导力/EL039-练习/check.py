WINDOW = range(8)
ITEMS = frozenset({"fern", "shell", "reed"})
PRIMARY = {"red": (0, 4), "blue": (5, 8)}
SHADOW = {"blue": (3, 5)}
SLIPS = (
    ("round2", "blue", "fern", "accepted"),
    ("round2", "blue", "fern", "accepted"),
    ("round1", "blue", "shell", "accepted"),
    ("round2", "blue", "shell", "seen"),
    ("round2", "red", "reed", "accepted"),
)

def active(intervals, t):
    return tuple(k for k, (a, b) in intervals.items() if a <= t < b)

def acked(slips, round_id, receiver):
    return frozenset(item for r, team, item, verb in slips
                     if r == round_id and team == receiver and verb == "accepted" and item in ITEMS)

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("primary-gap", [t for t in WINDOW if not active(PRIMARY, t)], [4])
check("shadow-in-gap", active(SHADOW, 4), ("blue",))
check("primary-left", active(PRIMARY, 3), ("red",))
check("primary-right", active(PRIMARY, 5), ("blue",))
check("overlap-detected", active(PRIMARY | {"gold": (5, 6)}, 5), ("blue", "gold"))
accepted = acked(SLIPS, "round2", "blue")
check("confirmed", sorted(accepted), ["fern"])
check("remaining", sorted(ITEMS - accepted), ["reed", "shell"])
check("wrong-round", sorted(acked(SLIPS, "round1", "blue")), ["shell"])
check("wrong-receiver", sorted(acked(SLIPS, "round2", "red")), ["reed"])
check("no-slips", acked((), "round2", "blue"), frozenset())
