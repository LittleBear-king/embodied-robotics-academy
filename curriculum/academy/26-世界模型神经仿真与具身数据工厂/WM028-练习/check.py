"""WM028: fictional paper game labels; no physical commands."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product

V1, V2 = "paper-v1", "paper-v2"
MISSING = object()


@dataclass(frozen=True)
class Landing:
    x: F
    y: F


@dataclass(frozen=True)
class Offset:
    dx: F
    dy: F
    repetitions: int
    repetitions_supplied: bool


@dataclass(frozen=True)
class Stay:
    pass


@dataclass(frozen=True)
class Rejection:
    code: str


SLOTS = {
    (V1, "place"): (Landing, ("x", "y")),
    (V1, "move"): (Offset, ("dx", "dy")),
    (V1, "stay"): (Stay, ()),
    (V2, "move"): (Landing, ("x", "y")),
    (V2, "shift"): (Offset, ("dx", "dy")),
    (V2, "stay"): (Stay, ()),
}
SCALES = {(V1, "G"): F(1), (V2, "G"): F(1), (V2, "H"): F(1, 2)}


def require(condition, description):
    if not condition:
        raise RuntimeError(description)


def table_decode(r):
    if type(r) is not dict or type(r.get("version")) is not str or r["version"] not in (V1, V2):
        return Rejection("version")
    ver, mode = r["version"], r.get("mode")
    if type(mode) is not str or (ver, mode) not in SLOTS:
        return Rejection("mode")
    cls, fields = SLOTS[ver, mode]
    required = {"version", "mode"} | ({"unit", *fields} if fields else set())
    optional = {"repetitions"} if cls is Offset else set()
    if not required <= r.keys() <= required | optional:
        return Rejection("fields")
    if cls is Stay:
        return Stay()
    unit = r["unit"]
    if type(unit) is not str or (ver, unit) not in SCALES:
        return Rejection("unit")
    values = tuple(r[k] for k in fields)
    if any(type(v) is not int for v in values):
        return Rejection("number")
    normalized = tuple(SCALES[ver, unit] * v for v in values)
    bound = 0 if cls is Landing else -4
    if any(not bound <= x <= 4 for x in normalized):
        return Rejection("range")
    if cls is Landing:
        return Landing(*normalized)
    supplied = "repetitions" in r
    reps = r["repetitions"] if supplied else 1
    if type(reps) is not int or not 0 <= reps <= 3:
        return Rejection("quantity")
    return Offset(*normalized, reps, supplied)


def branch_decode(r):
    if type(r) is not dict:
        return Rejection("version")
    ver = r.get("version")
    if type(ver) is not str or ver not in {"paper-v1", "paper-v2"}:
        return Rejection("version")
    code = r.get("mode")
    if type(code) is not str:
        return Rejection("mode")
    payload = set(r) - {"version", "mode"}
    if code == "stay":
        return Stay() if not payload else Rejection("fields")
    if ver == "paper-v1":
        absolute = code == "place"
        relative = code == "move"
    else:
        absolute = code == "move"
        relative = code == "shift"
    if not (absolute or relative):
        return Rejection("mode")
    if absolute:
        if payload != {"unit", "x", "y"}:
            return Rejection("fields")
        a, b = r["x"], r["y"]
    else:
        if payload not in ({"unit", "dx", "dy"}, {"unit", "dx", "dy", "repetitions"}):
            return Rejection("fields")
        a, b = r["dx"], r["dy"]
    unit = r["unit"]
    if type(unit) is not str:
        return Rejection("unit")
    if unit == "G":
        den = 1
    elif unit == "H" and ver == "paper-v2":
        den = 2
    else:
        return Rejection("unit")
    if type(a) is not int or type(b) is not int:
        return Rejection("number")
    cap = 4 * den
    if (absolute and (min(a, b) < 0 or max(a, b) > cap)) or (
            relative and max(abs(a), abs(b)) > cap):
        return Rejection("range")
    if absolute:
        return Landing(F(a, den), F(b, den))
    n = r.get("repetitions", 1)
    if type(n) is not int or n < 0 or n > 3:
        return Rejection("quantity")
    return Offset(F(a, den), F(b, den), n, "repetitions" in payload)


def resolve(action, current):
    # A mathematical endpoint query only, with no motion, execution or path model.
    if isinstance(action, Rejection):
        return action
    if isinstance(action, Landing):
        return action.x, action.y
    if not (type(current) is tuple and len(current) == 2 and
            all(type(x) is F and x.denominator in (1, 2) and 0 <= x <= 4 for x in current)):
        return Rejection("current")
    if isinstance(action, Stay):
        return current
    vals = current[0] + action.repetitions * action.dx, current[1] + action.repetitions * action.dy
    if any(not 0 <= x <= 4 for x in vals):
        return Rejection("endpoint")
    return vals


def fixtures():
    payload_kinds = ("abs", "rel", "mixed", "empty")
    for ver, mode, unit, value, layout, n in product(
            (V1, V2, "paper-v3", 1), ("stay", "place", "move", "shift", "other"),
            ("G", "H", "X"), (-9, -8, -1, 0, 1, 4, 8, 9, True, 1.0),
            payload_kinds, (MISSING, 0, 1, 3, 4, True, None)):
        r = {"version": ver, "mode": mode}
        if layout != "empty":
            r["unit"] = unit
        if layout in ("abs", "mixed"):
            r.update(x=value, y=0)
        if layout in ("rel", "mixed"):
            r.update(dx=value, dy=0)
        if n is not MISSING:
            r["repetitions"] = n
        yield r


def main():
    columns = Counter()
    for r in fixtures():
        a, b = table_decode(r), branch_decode(r)
        require(a == b, repr(r))
        columns[a.code if isinstance(a, Rejection) else type(a).__name__] += 1

    start = F(2), F(3)
    abs_zero = dict(version=V2, mode="move", unit="H", x=0, y=0)
    rel_zero = dict(version=V1, mode="move", unit="G", dx=0, dy=0)
    half_step = dict(version=V2, mode="shift", unit="H", dx=1, dy=-1)
    whole_step = dict(half_step, unit="G")
    one = table_decode(dict(half_step, repetitions=1))
    default = table_decode(half_step)
    zero = table_decode(dict(half_step, repetitions=0))
    require(resolve(table_decode(abs_zero), start) == (F(0), F(0)), "absolute zero")
    require(resolve(table_decode(rel_zero), start) == start, "relative zero")
    require(resolve(table_decode(abs_zero), None) == (F(0), F(0)), "absolute is independent")
    require(resolve(default, None) == Rejection("current"), "offset needs context")
    require(default != one and resolve(default, start) == resolve(one, start) == (F(5, 2), F(5, 2)),
            "default provenance")
    require(resolve(zero, start) == start and zero.dx == F(1, 2), "zero count has no displacement")
    require(resolve(table_decode(whole_step), start) == (F(3), F(2)), "units alter endpoint")
    require(table_decode(dict(rel_zero, version=V2)) == Rejection("fields"), "spelling reused")
    require(table_decode(dict(half_step, x=0)) == Rejection("fields"), "mixed syntax")
    require(table_decode(dict(half_step, repetitions=0, dx=9)) == Rejection("range"), "zero not bypass")
    require(resolve(default, (F(4), F(0))) == Rejection("endpoint"), "out-of-board not clamped")
    require(resolve(Stay(), start) == start and Stay() != zero, "stay distinct from offset")

    print("generated records:", sum(columns.values()), sorted(columns.items()))
    print("v2 absolute zero / v1 relative zero:", resolve(table_decode(abs_zero), start),
          resolve(table_decode(rel_zero), start))
    print("half / whole / explicit zero repetitions:", resolve(default, start),
          resolve(table_decode(whole_step), start), resolve(zero, start))
    print("typed version, mixed keys, default provenance, endpoint witnesses passed")


if __name__ == "__main__":
    main()
