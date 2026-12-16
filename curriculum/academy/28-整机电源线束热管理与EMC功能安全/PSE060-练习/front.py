from itertools import product

GRID = tuple(product(range(3), repeat=3))


def check(cards):
    if any(len(v) != 3 or any(type(i) is not int or i not in range(3) for i in v)
           for v in cards):
        raise ValueError("bad classroom dimension")
    return frozenset(cards)


def direct(cards):
    vals = check(cards)
    return {p for p in vals
            if not any(q != p and all(a >= b for a,b in zip(q,p)) for q in vals)}


def lattice(cards):
    pending = set(check(cards))
    kept = set()
    for p in sorted(pending, key=lambda v: (-sum(v), v)):
        if p not in pending:
            continue
        kept.add(p)
        x,y,z = p
        for q in product(range(x+1), range(y+1), range(z+1)):
            pending.discard(q)
    return kept


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    example = ((2,0,2),(0,2,2),(1,1,0),(0,0,1))
    require(direct(example)==lattice(example)==set(example[:3]), "independent options")
    require(direct(((1,1,1),(1,1,1),(0,1,1)))=={(1,1,1)}, "equal signature")
    require(direct(())==lattice(())==set(), "no candidate")
    require(lattice(((2,2,2),(1,1,1),(2,2,1)))=={(2,2,2)}, "unique top")
    n = 0
    for workbook in product(GRID, repeat=3):
        d = direct(workbook)
        require(d == lattice(workbook) == lattice(workbook[::-1]), "tuple coverage")
        require(all(any(all(a >= b for a,b in zip(q,p)) for q in d)
                    for p in workbook), "witness")
        n += 1
    for bad in [((0,0),), ((0,0,3),), ((False,1,1),), ((0,-1,2),)]:
        for f in (direct,lattice):
            try:
                f(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad tuple")
    print(f"PSE060 fictional ordered triples={n} vector grid={len(GRID)}")
    print("worked=4 malformed=4 same frontier plus domination witnesses")


if __name__ == "__main__":
    main()
