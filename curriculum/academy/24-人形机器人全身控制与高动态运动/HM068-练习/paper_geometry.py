"""Exact similarity checks for synthetic points on static paper."""
from fractions import Fraction as F
from itertools import combinations, product

KEYS = ("A","B","C","D")
BASE = ((0,0),(4,0),(1,2),(2,3))
PRINT = ((7,-3),(7,5),(3,-1),(1,1))
MIRROR = tuple((x,-y) for x,y in BASE)
STRETCH = tuple((2*x,3*y) for x,y in BASE)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def ordered(entries):
    by_key = dict(entries)
    if len(by_key) != len(entries) or set(by_key) != set(KEYS):
        raise ValueError("missing, repeated, or unknown paper mark")
    return tuple(by_key[key] for key in KEYS)


def normalize(points):
    (ax,ay),(bx,by),*rest = points
    u,v = bx-ax,by-ay
    denom = u*u+v*v
    if not denom:
        raise ValueError("zero reference edge")
    return tuple((F(u*(x-ax)+v*(y-ay),denom), F(u*(y-ay)-v*(x-ax),denom))
                 for x,y in points)


def distances(points):
    def squared(i,j):
        x,y = points[i]
        u,v = points[j]
        return (x-u)**2+(y-v)**2
    denom = squared(0,1)
    if not denom:
        raise ValueError("zero reference edge")
    return tuple(F(squared(i,j))/denom for i,j in combinations(range(4),2))


def reflected(points):
    return tuple((x,-y) for x,y in points)


def opposite_print(point, k, mirror, scale, shift):
    x,y = point
    if mirror:
        y = -y
    for _ in range(k):
        x,y = -y,x
    return scale*x+shift[0], scale*y+shift[1]


def main():
    z = normalize(BASE)
    require(z[2:] == ((F(1,4),F(1,2)),(F(1,2),F(3,4))), "paper coordinates")
    require(normalize(PRINT) == z, "proper copy")
    require(normalize(MIRROR) == reflected(z) and normalize(MIRROR) != z,
            "mirror is distinct if chirality matters")
    require(distances(BASE) == distances(MIRROR), "distance ambiguity")
    require(distances(STRETCH)[1] == F(5,8) != distances(BASE)[1],
            "anisotropic copy")
    require(distances((BASE[0],BASE[1],BASE[3],BASE[2])) != distances(BASE),
            "identity is not sorted length")
    require(normalize(((0,0),(4,0),(1,0),(2,0))) ==
            reflected(normalize(((0,0),(4,0),(1,0),(2,0)))), "collinear")
    named = tuple(zip(KEYS,BASE))
    require(ordered(named[::-1]) == BASE, "key mapping")
    for invalid in (named[:-1], named[:-1]+(named[0],)):
        try:
            ordered(invalid)
        except ValueError:
            continue
        raise RuntimeError("invalid mark registry")
    try:
        normalize(((0,0),(0,0),(1,2),(2,1)))
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted a zero reference edge")

    grid = tuple(product(range(-1,2),repeat=2))
    layouts = [((0,0),(2,0),a,b) for a,b in product(grid,repeat=2)]
    records = [(normalize(points),distances(points)) for points in layouts]
    pairs = copies = 0
    for (a,d),(b,e) in product(records,repeat=2):
        require((d == e) == (a == b or a == reflected(b)), "distance vs coordinate")
        pairs += 1
    for points,(original,delta) in zip(layouts,records):
        for k,mirror,scale,shift in product(range(4),(False,True),(1,2),((0,0),(7,-3))):
            moved = tuple(opposite_print(point,k,mirror,scale,shift) for point in points)
            require(distances(moved) == delta, "copy distances")
            require(normalize(moved) == (reflected(original) if mirror else original),
                    "copy oriented coordinates")
            copies += 1
    print("PAPER C=(1/4,1/2) D=(1/2,3/4) mirror_keeps_distances=true stretch_AC=5/8")
    print(f"PASS pair_comparisons={pairs} transformed_copies={copies}")


if __name__ == "__main__":
    main()
