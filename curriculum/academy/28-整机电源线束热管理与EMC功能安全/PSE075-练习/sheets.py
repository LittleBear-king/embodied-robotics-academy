from itertools import permutations, product

IDS = tuple(range(4))
IDENTITY = IDS


def check(p):
    if len(p) != 4 or any(type(v) is not int for v in p) or set(p) != set(IDS):
        raise ValueError("invalid fictional page list")


def compose(second, first):
    check(second)
    check(first)
    return tuple(second[i] for i in first)


def inverse_direct(p):
    check(p)
    table = [None]*4
    for i,j in enumerate(p):
        table[j] = i
    return tuple(table)


def inverse_search(p):
    check(p)
    candidates = [q for q in permutations(IDS) if compose(q,p)==IDENTITY]
    if len(candidates)!=1:
        raise RuntimeError("not a unique inverse")
    return candidates[0]


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    all_p = tuple(permutations(IDS))
    for p in all_p:
        d = inverse_direct(p)
        require(d == inverse_search(p), "exact inverse")
        require(compose(p,d) == compose(d,p) == IDENTITY, "both sides")
    for p,q in product(all_p,repeat=2):
        out = compose(q,p)
        require(inverse_direct(out) == compose(inverse_direct(p),inverse_direct(q)),
                "reverse order composition")
        for r in all_p:
            require(compose(r,compose(q,p)) == compose(compose(r,q),p), "associativity")
    p,q = (1,0,2,3),(0,2,1,3)
    require(compose(q,p) != compose(p,q), "noncommuting")
    final = compose(q,p)
    require(compose(compose(inverse_direct(q),inverse_direct(p)), final) != IDENTITY,
            "same-order inverse is wrong")
    require(final[3] == 3 and final != IDENTITY, "sentinel alone insufficient")
    for bad in [(0,1,2),(0,0,2,3),(0,1,2,4),(0,1,2,True)]:
        for f in (inverse_direct,inverse_search):
            try:
                f(bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid paper list")
    print("PSE075 fictional permutations=24 ordered pairs=576 ordered triples=13824")
    print("malformed=4 two-sided inverses and noncommuting witness")


if __name__ == "__main__":
    main()
