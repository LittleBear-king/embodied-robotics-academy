"""Synthetic paper parabola and separate initial coordinate projection."""
from fractions import Fraction as F

ACC = F(-2)
DT = F(1, 2)
RAW = (F(4), F(3), F(1))  # height tag, transverse annotation, slope
PROJECTED = (F(4), F(0), F(1))


def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def project(state):
    h, _, v = state
    return h, F(0), v


def closed(state, i):
    h, tag, v = state
    t = i * DT
    return h+v*t+ACC*t*t/2, tag, v+ACC*t


def difference(state):
    h, tag, v = state
    result = [state]
    for _ in range(3):
        next_v = v + ACC * DT
        h += (v + next_v) * DT / 2
        v = next_v
        result.append((h, tag, v))
    return tuple(result)


def old_slope(state):
    h, tag, v = state
    result = [state]
    for _ in range(3):
        h += v * DT
        v += ACC * DT
        result.append((h, tag, v))
    return tuple(result)


def main():
    fixed = project(RAW)
    need(fixed == PROJECTED and project(fixed) == fixed, "projection/idempotence")
    exact = tuple(closed(fixed, i) for i in range(4))
    need(exact == difference(fixed), "independent routes")
    need(tuple(row[0] for row in exact) == (4, F(17,4), 4, F(13,4)), "literal heights")
    raw = tuple(closed(RAW, i) for i in range(4))
    need(tuple(project(s) for s in raw) == exact and raw != exact, "initial projection scope")
    old = old_slope(fixed)
    errors = tuple(a[0]-b[0] for a,b in zip(old,exact,strict=True))
    need(errors == (0,F(1,4),F(1,2),F(3,4)), "left sum discrepancy")
    need(tuple(row[2] for row in old) == tuple(row[2] for row in exact), "slopes agree")
    print("raw=", ",".join(map(str,RAW)), " projected=", ",".join(map(str,fixed)), sep="")
    print("exact="+";".join(",".join(map(str,row)) for row in exact))
    print("old_height_error="+",".join(map(str,errors)))
    print("checks=initial_only,closed_vs_trapezoid,identical_slopes_different_heights")

if __name__ == "__main__":
    main()
