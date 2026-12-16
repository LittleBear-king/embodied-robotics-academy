OLD = {"drawing": "D1", "card": "A", "rim": (19, 21)}
NEW = {"drawing": "D1", "card": "B", "rim": None}
OLD_WITNESS = ("A", "m1", (19, 21))

def legal(witness, card, method="m1"):
    return witness[:2] == (card, method)

def band(witness, card, method="m1"):
    if witness is None or not legal(witness, card, method):
        return "unknown"
    lower, upper = witness[2]
    if lower > upper:
        raise ValueError("invalid bounds")
    if lower >= 19 and upper <= 21:
        return "within"
    if upper < 19 or lower > 21:
        return "outside"
    return "unknown"

def check(label, got, expected):
    if got != expected:
        raise ValueError(f"{label}: {got!r} != {expected!r}")
    print(f"{label}: {got}")

check("same drawing", OLD["drawing"] == NEW["drawing"], True)
check("historical witness", band(OLD_WITNESS, "A"), "within")
check("not transported", band(OLD_WITNESS, "B"), "unknown")
check("missing new", band(None, "B"), "unknown")
check("other method", band(("B", "m2", (19, 21)), "B"), "unknown")
check("new evidence", band(("B", "m1", (20, 21)), "B"), "within")
check("boundary crosses", band(("B", "m1", (20, 22)), "B"), "unknown")
check("outside", band(("B", "m1", (22, 23)), "B"), "outside")
try:
    band(("B", "m1", (22, 20)), "B")
except ValueError:
    print("inverted rejected")
else:
    raise RuntimeError("inverted bounds accepted")
