"""Static classroom square-score integration, not a physical model."""
from fractions import Fraction as F
from itertools import combinations_with_replacement, product

PAGE = (F(0), F(3))
COLOR = ((0,1),(F(3,2),F(5,2)))


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def normalized(windows):
    merged = []
    for a,b in sorted((F(a),F(b)) for a,b in windows):
        if not PAGE[0] <= a <= b <= PAGE[1]:
            raise ValueError("invalid paper window")
        if a == b:
            continue
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b,merged[-1][1]))
        else:
            merged.append((a,b))
    return tuple(merged)


def area(a,b):
    return ((F(b)-1)**3-(F(a)-1)**3)/3


def merge_route(windows):
    return sum(area(a,b) for a,b in normalized(windows))


def atomic_route(windows):
    edges = set(PAGE)
    for a,b in windows:
        if not PAGE[0] <= a <= b <= PAGE[1]:
            raise ValueError("invalid paper window")
        edges.update((F(a),F(b)))
    edges = sorted(edges)
    inside = outside = F(0)
    for a,b in zip(edges,edges[1:]):
        mid = (a+b)/2
        score = (b-a)*((a-1)**2+4*(mid-1)**2+(b-1)**2)/6
        if any(left <= mid < right for left,right in windows):
            inside += score
        else:
            outside += score
    return inside,outside


def main():
    inside,outside = atomic_route(COLOR)
    require((inside,outside) == (F(17,12),F(19,12)), "paper score")
    require(merge_route(COLOR) == inside, "independent paper score")
    require(inside < F(3,2) and inside > F(4,3), "two paper thresholds")
    unknown = (1,F(3,2))
    require(area(*unknown) == F(1,24), "unknown label score")
    upper = merge_route(COLOR+(unknown,))
    require((inside,upper) == (F(17,12),F(35,24)), "unknown label bounds")
    require(inside < F(23,16) < upper, "unknown status")
    overlaps = ((0,2),(1,3))
    require(merge_route(overlaps) == 3 and
            sum(area(a,b) for a,b in overlaps) == F(10,3), "overlap not double-counted")
    require(merge_route(((0,1),(1,3))) == 3, "edge is zero-length")
    require(merge_route(((1,1),)) == 0 and atomic_route(()) == (0,3),
            "empty window vs whole page")
    require(area(F(3,2),2)+area(2,F(5,2)) == F(13,12), "split unchanged")
    for invalid in (((-1,1),),((2,1),),((2,4),)):
        try:
            merge_route(invalid)
        except ValueError:
            continue
        raise RuntimeError("accepted invalid paper window")
    edges = [F(i,2) for i in range(7)]
    options = tuple(combinations_with_replacement(edges,2))
    comparisons = 0
    for a,b in product(options,repeat=2):
        target = merge_route((a,b))
        color,gray = atomic_route((a,b))
        require(target == color, ("independent tile check",a,b))
        require(color+gray == area(*PAGE), "whole page accounting")
        require(0 <= color <= area(*a)+area(*b), "overlap bound")
        comparisons += 1
    print("PAPER colored=17/12 gray=19/12 total=3 missing_label_range=17/12,35/24")
    print(f"PASS exact_window_pairs={comparisons} independent_routes=2")


if __name__ == "__main__":
    main()
