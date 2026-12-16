"""Inert mathematics on fictional scoring slips."""
from fractions import Fraction as F

SEAL_OLD = ("art", "map")
SEAL_NOW = ("art", "map", "music")
INK = {"art": ("ink", F(2)), "map": ("star", F(4)), "music": ("ink", F(3, 2))}

def old_read(mark):
    unit, n = mark
    if unit != "ink" or n.denominator != 1 or not 0 <= n <= 5:
        return None
    return int(n)

def retained(mark):
    unit, n = mark
    return (unit, int(n)) if unit == "ink" and old_read(mark) is not None else None

def check(name, actual, expected):
    if actual != expected:
        raise AssertionError(f"{name}: {actual!r} != {expected!r}")
    print(f"{name}: {actual}")

check("frozen names differ from current names", SEAL_OLD == SEAL_NOW, False)
check("common integer source is readable", old_read(INK["art"]), 2)
check("same printed numeral with different meaning is rejected", old_read(INK["map"]), None)
check("fraction not silently rounded", old_read(INK["music"]), None)
check("current marks preserved by comparison", INK,
      {"art": ("ink", F(2)), "map": ("star", F(4)), "music": ("ink", F(3, 2))})
check("current confirmed common subset", tuple(k for k in SEAL_NOW if old_read(INK[k]) is not None), ("art",))
check("retained advance work differs from old snapshot",
      tuple(k for k in SEAL_NOW if k not in SEAL_OLD), ("music",))
check("valid zero readable", old_read(("ink", F(0))), 0)
check("valid upper edge readable", old_read(("ink", F(5))), 5)
check("beyond upper edge rejected", old_read(("ink", F(6))), None)
check("integer common round trip", retained(("ink", F(5))), ("ink", 5))
check("same numeral is not enough", retained(("star", F(5))), None)
