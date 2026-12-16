from itertools import permutations, product

LABELS = frozenset("abcde")


def check(a,b):
    if any(type(s) is not str or len(s)!=5 or set(s)!=LABELS for s in (a,b)):
        raise ValueError("invalid classroom exhibit list")


def positions(a,b):
    check(a,b)
    ra={label:i for i,label in enumerate(a)}
    rb={label:i for i,label in enumerate(b)}
    return sum(abs(ra[label]-rb[label]) for label in LABELS)


def prefixes(a,b):
    check(a,b)
    return sum(len(set(a[:i])^set(b[:i])) for i in range(1,5))


def require(ok,label):
    if not ok:
        raise RuntimeError(label)


def main():
    for a,b,v in [("abcde","abcde",0),("abcde","bacde",2),
                  ("abcde","bcdae",6),("abcde","edcba",12),
                  ("abcde","ebcda",8)]:
        require(positions(a,b)==prefixes(a,b)==v,"worked proof")
    all_rows=tuple("".join(x) for x in permutations("abcde"))
    checked=0
    max_dist=0
    for a,b in product(all_rows,repeat=2):
        d=positions(a,b)
        require(d==prefixes(a,b)==positions(b,a),"exact equivalence and symmetry")
        require(d%2==0 and (d==0)==(a==b),"parity and identity")
        require(d==positions(a[::-1],b[::-1]),"mirror both")
        max_dist=max(d,max_dist)
        checked+=1
    require((checked,max_dist)==(14400,12),"finite boundary")
    for a,b in [("abcde","abcd"),("abcde","abcdd"),("abcde","abcdf"),(False,"abcde")]:
        for f in (positions,prefixes):
            try:
                f(a,b)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad classroom membership")
    print(f"PSE080 fictional orders={len(all_rows)} pairs={checked} max={max_dist}")
    print("worked=5 malformed=4 paired reverse and complete prefix agreement")


if __name__ == "__main__":
    main()
