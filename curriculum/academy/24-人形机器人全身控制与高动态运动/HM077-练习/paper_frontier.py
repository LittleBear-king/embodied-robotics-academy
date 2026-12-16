"""Finite comparison of synthetic classroom paper proposals."""
from itertools import combinations_with_replacement, groupby, product

BOOK = (("A",(2,6),"yes"), ("B",(4,3),"yes"), ("C",(7,2),"yes"),
        ("D",(6,5),"yes"), ("E",(4,3),"yes"), ("F",(1,1),"unknown"),
        ("G",(1,2),"no"))


def require(valid, reason):
    if not valid:
        raise RuntimeError(reason)


def eligible(rows):
    keys = {key for key,values,gate in rows}
    if len(keys) != len(rows) or any(g not in {"yes","no","unknown"} for _,_,g in rows):
        raise ValueError("invalid paper registry")
    return {key: values for key,values,gate in rows if gate == "yes"}


def dominates(p,q):
    return all(x <= y for x,y in zip(p,q)) and any(x < y for x,y in zip(p,q))


def by_pairs(points):
    return {k for k,p in points.items()
            if not any(dominates(q,p) for j,q in points.items() if j != k)}


def by_batches(points):
    ordered = sorted((p[0],p[1],k) for k,p in points.items())
    front = set()
    best_earlier = None
    for c,batch in groupby(ordered,key=lambda row:row[0]):
        same_cost = list(batch)
        smallest = min(r for cost,r,k in same_cost)
        if best_earlier is None or smallest < best_earlier:
            front.update(k for cost,r,k in same_cost if r == smallest)
            best_earlier = smallest
    return front


def from_box_corners(a,b):
    lowest_a,highest_a = tuple(zip(*a))
    lowest_b,highest_b = tuple(zip(*b))
    return dominates(lowest_a,highest_b),dominates(highest_a,lowest_b)


def contained_points(box):
    return product(*(range(lo,hi+1) for lo,hi in box))


def main():
    points = eligible(BOOK)
    require(by_pairs(points) == by_batches(points) == set("ABCE"), "paper frontier")
    require({k for k,p in points.items() if dominates(p,points["D"])} == {"B","E"},
            "excluded paper witness")
    upgraded = tuple((k,p,"yes" if k == "F" else flag) for k,p,flag in BOOK)
    require(by_pairs(eligible(upgraded)) == {"F"}, "clearance changes domain")
    require(by_pairs({k:p for k,p in points.items() if k not in "BE"}) == set("ACD"),
            "removed witnesses")
    require(dominates((4,3),(4,4)) and not dominates((4,3),(4,3)), "strictness")
    require(from_box_corners(((2,4),(2,5)), ((4,6),(5,7))) == (True,False),
            "strict boundary equality")
    try:
        eligible(BOOK+(BOOK[0],))
    except ValueError:
        pass
    else:
        raise RuntimeError("accepted duplicate paper key")

    triples = 0
    grid = tuple(product(range(3),repeat=2))
    for coords in product(grid,repeat=3):
        fixed = dict(zip("ABC",coords))
        require(by_pairs(fixed) == by_batches(fixed), "frontier comparison")
        triples += 1
    intervals = tuple(combinations_with_replacement(range(3),2))
    boxes = tuple(product(intervals,repeat=2))
    comparisons = 0
    for a,b in product(boxes,repeat=2):
        flags = [dominates(p,q) for p,q in product(contained_points(a),contained_points(b))]
        require(from_box_corners(a,b) == (any(flags),all(flags)), "box semantics")
        comparisons += 1
    print("PAPER frontier=A,B,C,E dominated_D_by=B,E pending=F ineligible=G")
    print(f"PASS fixed_catalogs={triples} box_pairs={comparisons} independent_routes=2")


if __name__ == "__main__":
    main()
