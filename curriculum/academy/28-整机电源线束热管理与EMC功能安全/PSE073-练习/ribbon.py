from itertools import combinations, product

P = 5
GRID = tuple(range(P))


def check(row):
    if len(row) != P or any(v is not None and (type(v) is not int or v not in GRID) for v in row):
        raise ValueError("invalid classroom ink")


def complete(a,b):
    return tuple((a*x+b)%P for x in GRID)


def minimum(row, candidates):
    present = [(i,v) for i,v in enumerate(row) if v is not None]
    costs = {c: sum(c[i] != v for i,v in present) for c in candidates}
    best = min(costs.values())
    return best, frozenset(c for c,cost in costs.items() if cost == best)


def full(row):
    check(row)
    return minimum(row,(complete(a,b) for a,b in product(GRID,repeat=2)))


def anchors(row):
    check(row)
    solid = [(i,v) for i,v in enumerate(row) if v is not None]
    if len(solid) < 2:
        return full(row)
    candidates = set()
    for (i,u),(j,v) in combinations(solid,2):
        slope = (v-u)*pow(j-i,-1,P)%P
        candidates.add(complete(slope,(u-slope*i)%P))
    return minimum(row,candidates)


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    require(full((1,2,3,4,0)) == (0,frozenset({(1,2,3,4,0)})), "clear")
    require(full((1,0,None,4,0)) == (1,frozenset({(1,2,3,4,0)})), "one mismatch and one blank")
    require(len(full((None,None,0,None,None))[1]) == 5, "one known")
    require(len(full((None,)*5)[1]) == 25, "no known")
    require(len(full((None,0,0,None,4))[1]) > 1, "ambiguous beyond guarantee")
    unique = 0
    certified = 0
    for row in product((*GRID,None),repeat=P):
        a,b = full(row),anchors(row)
        require(a == b, "best score and entire witness set")
        unique += len(a[1]) == 1
        if 2*a[0]+row.count(None) < 4:
            require(len(a[1]) == 1, "separation certificate")
            certified += 1
    for bad in [(0,0), (None,None,5,0,0), (None,None,True,0,0)]:
        for f in (full,anchors):
            try:
                f(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("illegal classroom row")
    print(f"PSE073 fictional strips=7776 unique={unique} certified={certified}")
    print("worked=5 malformed=3 exact score and entire best set")


if __name__ == "__main__":
    main()
