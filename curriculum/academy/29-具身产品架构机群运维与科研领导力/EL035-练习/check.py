from fractions import Fraction

CARDS = {
    "A": ("round", "plain", 2),
    "B": ("round", "plain", 4),
    "C": ("round", "striped", 1),
    "D": ("round", "striped", None),
    "E": ("square", "plain", 1),
    "F": ("round", "plain", (2, 3)),
    "G": ("round", "plain", (1, 2)),
}

def verdict(card, texture=None):
    shape, pattern, scores = card
    if shape != "round" or texture is not None and pattern != texture:
        return "out"
    if scores is None:
        return "unknown"
    lo, hi = scores if isinstance(scores, tuple) else (scores, scores)
    if lo > hi:
        raise ValueError("reversed interval")
    if hi < 2:
        return "counter"
    if lo >= 2:
        return "supports"
    return "unknown"

def bounds(results):
    target = [r for r in results if r != "out"]
    if not target:
        return None
    failures = target.count("counter")
    return Fraction(failures, len(target)), Fraction(failures + target.count("unknown"), len(target))

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

main = {key: verdict(value) for key, value in CARDS.items()}
for key, expected in zip("ABCDEFG", ("supports", "supports", "counter", "unknown", "out", "supports", "unknown")):
    check(key, main[key], expected)
check("wide", bounds(main.values()), (Fraction(1, 6), Fraction(1, 2)))
check("plain", bounds(verdict(v, "plain") for v in CARDS.values()), (Fraction(0), Fraction(1, 4)))
check("empty", bounds(["out"]), None)
try:
    verdict(("round", "plain", (3, 2)))
except ValueError:
    print("reversed rejected")
else:
    raise RuntimeError("reversed accepted")
