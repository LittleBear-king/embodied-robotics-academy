"""Exact static set intersections for fictional colored rectangles."""
from fractions import Fraction as F
from itertools import combinations, product

A = (0,2,0,2)
CASES = ((2,4,1,3),(2,4,2,4),(1,3,1,3),(3,4,0,2))


def require(valid, why):
    if not valid:
        raise RuntimeError(why)


def clip(a,b):
    if any(x0 >= x1 or y0 >= y1 for x0,x1,y0,y1 in (a,b)):
        raise ValueError("paper rectangles must have positive width")
    wx = min(a[1],b[1])-max(a[0],b[0])
    wy = min(a[3],b[3])-max(a[2],b[2])
    if wx < 0 or wy < 0:
        kind = "empty"
    elif wx == 0 and wy == 0:
        kind = "point"
    elif wx == 0 or wy == 0:
        kind = "line"
    else:
        kind = "area"
    return kind,max(0,wx)*max(0,wy)


def grid_kind(a,b):
    common = []
    for x,y in product(range(4),repeat=2):
        if all(l <= x <= r and t <= y <= z for l,r,t,z in (a,b)):
            common.append((x,y))
    if not common:
        return "empty"
    if len(common) == 1:
        return "point"
    if len({x for x,y in common}) == 1 or len({y for x,y in common}) == 1:
        return "line"
    return "area"


def axis_bounds(al,ar,bl,br,range_min,range_max,strict):
    left,right = al-br,ar-bl
    if strict:
        return range_max > left and range_min < right, left < range_min <= range_max < right
    return range_max >= left and range_min <= right, left <= range_min <= range_max <= right


def candidates(a,b,cuts):
    ends = sorted({a,b} | {q for q in cuts if a <= q <= b})
    return set(ends) | {(x+y)/2 for x,y in zip(ends,ends[1:])}


def shift(box,x,y):
    l,r,t,b = box
    return l+x,r+x,t+y,b+y


def main():
    require(tuple(clip(A,b) for b in CASES) ==
            (("line",0),("point",0),("area",1),("empty",0)), "paper examples")
    require(clip(A,(2,3,3,4))[0] == "empty", "zero width on only one axis")
    try:
        clip(A,(1,1,0,1))
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted zero-width source sheet")
    corners = tuple(combinations(range(4),2))
    rects = tuple(x_part+y_part for x_part,y_part in product(corners,repeat=2))
    checks = 0
    for a,b in product(rects,repeat=2):
        actual = clip(a,b)
        require(actual[0] == grid_kind(a,b), ("closed grid",a,b))
        require(actual == clip(b,a), "symmetric geometric category")
        require((actual[1] > 0) == (actual[0] == "area"), "area positive")
        checks += 1

    b = CASES[0]
    q = F(1,4)
    shift_checks = 0
    for lo,hi in ((-q,q),(-q,0),(0,0),(0,q)):
        for strict in (False,True):
            poss,must = axis_bounds(0,2,2,4,lo,hi,strict)
            flags = []
            for offset in candidates(F(lo),F(hi),(-4,0)):
                kind, score = clip(A,shift(b,offset,0))
                flags.append(kind == "area" if strict else kind != "empty")
            require((poss,must) == (any(flags),all(flags)), "open versus closed bounds")
            shift_checks += 1
    allowed = ((F(-1,2),F(1,2)),(F(1,2),F(-1,2)))
    require(all(clip(A,shift(CASES[1],dx,dy))[0] == "empty"
                for dx,dy in allowed), "actual coupled alternatives")
    require(clip(A,shift(CASES[1],F(-1,2),F(-1,2)))[0] == "area",
            "projection-mixing counterexample")
    print("PAPER categories=line,point,area,empty area_score=0,0,1,0")
    print(f"PASS rectangle_pairs={checks} shift_checks={shift_checks} independent_routes=2")


if __name__ == "__main__":
    main()
