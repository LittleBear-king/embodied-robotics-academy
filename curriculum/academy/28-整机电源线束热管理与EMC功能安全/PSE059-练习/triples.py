from itertools import combinations, product

ROWS = tuple(product(range(2), repeat=3))
PAIRS = tuple(combinations(range(3), 2))


def check(rows):
    if len(set(rows)) != len(rows) or any(
        len(row) != 3 or any(type(bit) is not int or bit not in (0,1) for bit in row)
        for row in rows
    ):
        raise ValueError("bad fictional row")


def projection(rows):
    check(rows)
    return tuple({(row[i],row[j]) for row in rows} for i,j in PAIRS)


def independent(rows):
    check(rows)
    return tuple({(a,b) for a,b in product(range(2), repeat=2)
                  if any(all(row[k] == v for k,v in ((i,a),(j,b))) for row in rows)}
                 for i,j in PAIRS)


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    even = tuple(r for r in ROWS if sum(r)%2 == 0)
    odd = tuple(r for r in ROWS if sum(r)%2 == 1)
    require(projection(even) == projection(odd), "pair appearances")
    require(set(even).isdisjoint(odd), "distinct runs")
    require(all(len(c) == 4 for c in projection(even)), "exact cover")
    require(set(even)|set(odd) == set(ROWS), "whole space")
    total = full_pairs = size_four = 0
    for mask in range(1<<len(ROWS)):
        rows = tuple(r for i,r in enumerate(ROWS) if mask & (1<<i))
        p = projection(rows)
        require(p == independent(rows), "full matrix")
        require(p == projection(rows[::-1]), "row identity")
        total += 1
        if all(len(c)==4 for c in p):
            full_pairs += 1
            require(len(rows) >= 4, "lower bound")
            if len(rows) == 4:
                require(rows == even or rows == odd, "minimal classification")
                size_four += 1
    require((total,full_pairs,size_four)==(256,35,2), "paper totals")
    for bad in [((0,0,0),(0,0,0)), ((0,0),), ((2,0,0),), ((True,0,0),)]:
        for f in (independent, projection):
            try:
                f(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad row accepted")
    print("PSE059 fictional subsets=256 all-pairs=35 minimal-four=2")
    print("pair columns=3 cells per projection=4 malformed=4")
    print("even-odd same projections disjoint exact triples")


if __name__ == "__main__":
    main()
