"""Static, exact coordinate correspondence between classroom print layouts."""
from fractions import Fraction as Q
from itertools import combinations_with_replacement

OLD = (0, 2, 5, 8)
NEW = (0, 1, 7, 9)


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def require_axes(old, new):
    if len(old) != len(new) or len(old) < 2 or any(
        b <= a for axis in (old, new) for a,b in zip(axis,axis[1:])
    ):
        raise ValueError("paper bookmarks must match and increase")


def coordinate(old, new, value):
    require_axes(old, new)
    for a,b,c,d in zip(old,old[1:],new,new[1:]):
        if a <= value <= b:
            return c + Q(value-a,b-a)*(d-c)
    raise ValueError("position outside paper range")


def width_by_segments(old, new, a, b):
    require_axes(old, new)
    if not old[0] <= a <= b <= old[-1]:
        raise ValueError("invalid paper interval")
    total = Q(0)
    for left,right,c,d in zip(old,old[1:],new,new[1:]):
        if a < right and b > left:
            total += Q(min(right,b)-max(left,a),right-left)*(d-c)
    return total


def main():
    red = tuple(coordinate(OLD,NEW,x) for x in (1,4))
    blue = tuple(coordinate(OLD,NEW,x) for x in (5,7))
    require(red == (Q(1,2),5) and blue == (7,Q(25,3)), "paper endpoints")
    require(tuple(coordinate(NEW,OLD,y) for y in red) == (1,4), "paper back-map")
    require(width_by_segments(OLD,NEW,1,4)+width_by_segments(OLD,NEW,5,7) ==
            Q(35,6), "paper band widths")
    first, second = width_by_segments(OLD,NEW,1,2), width_by_segments(OLD,NEW,2,4)
    require(4*first+second == 6, "preserved ink in paper column")
    require(first*4*Q(3,4)+second*3 == Q(27,2), "weighted location witness")
    require((2*4-2*1) == 6 and 2*(red[1]-red[0]) == 9, "density convention")
    positions = tuple(Q(i,4) for i in range(33))
    for x in positions:
        y = coordinate(OLD,NEW,x)
        require(coordinate(NEW,OLD,y) == x, ("exact inverse", x))
        require(coordinate(tuple(i+5 for i in OLD),tuple(i+10 for i in NEW),x+5) ==
                y+10, "uniform relabeling")
    bands = 0
    for a,b in combinations_with_replacement(positions,2):
        width = coordinate(OLD,NEW,b)-coordinate(OLD,NEW,a)
        require(width == width_by_segments(OLD,NEW,a,b), ("paper bands", a,b))
        require(width > 0 if a < b else width == 0, "order")
        bands += 1

    for invalid_new in ((0,7,1,9),(0,1,1,9),(0,1,9)):
        try:
            coordinate(OLD,invalid_new,1)
        except ValueError:
            continue
        raise RuntimeError("accepted inconsistent paper bookmarks")
    for bad in (-1,9):
        try:
            coordinate(OLD,NEW,bad)
        except ValueError:
            continue
        raise RuntimeError("allowed outside paper")
    try:
        width_by_segments(OLD,NEW,4,1)
    except ValueError:
        pass
    else:
        raise RuntimeError("reversed band treated as empty")

    print("PAPER red=[1/2,5) blue=[7,25/3) total_width=35/6 red_points=6")
    print(f"PASS exact_roundtrips={len(positions)} interval_width_checks={bands}")


if __name__ == "__main__":
    main()
