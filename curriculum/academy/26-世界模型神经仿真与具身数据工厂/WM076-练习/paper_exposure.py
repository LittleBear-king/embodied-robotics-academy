from fractions import Fraction
from itertools import combinations, product
from math import comb, prod

def closed(sizes, bad, budget):
    return prod(Fraction(comb(n-k,m), comb(n,m)) for n,k,m in zip(sizes,bad,budget))

def brute(sizes, bad, budget):
    plans = [tuple(combinations(range(n), m)) for n,m in zip(sizes,budget)]
    total = misses = 0
    for joint in product(*plans):
        total += 1
        if all(all(i >= k for i in sample) for k, sample in zip(bad,joint)):
            misses += 1
    return Fraction(misses,total)

def exposure(rows, frame):
    if any(x not in frame for x in rows):
        raise ValueError("out-of-frame identity")
    return len(rows), len(set(rows)), len(frame)

def main():
    checked = 0
    for sizes in product(range(1,5),repeat=3):
        levels = [tuple(range(n+1)) for n in sizes]
        for bad in product(*levels):
            for budget in product(*levels):
                if closed(sizes,bad,budget) != brute(sizes,bad,budget):
                    raise RuntimeError("hypergeometric mismatch")
                checked += 1
    frame = frozenset("ABCD")
    cases = [
        (("A","A","A","B"), (4,2,4)),
        (("A","B","C","D"), (4,4,4)),
        ((), (0,0,4)),
    ]
    for rows,value in cases:
        if exposure(rows,frame) != value:
            raise RuntimeError("bad exposure semantics")
    try:
        exposure(("Z",),frame)
    except ValueError:
        pass
    else:
        raise RuntimeError("unknown unit accepted")
    for n,k,m,value in [
        ((4,4),(1,2),(2,1),Fraction(1,4)),
        ((4,4),(1,2),(1,2),Fraction(1,8)),
        ((4,4),(1,2),(0,0),Fraction(1)),
        ((4,4),(1,0),(4,0),Fraction(0)),
        ((4,4),(0,1),(4,0),Fraction(1)),
        ((1,),(1,),(0,),Fraction(1)),
    ]:
        if closed(n,k,m) != value or brute(n,k,m) != value:
            raise RuntimeError("named example")
    print(f"hypergeometric_cases={checked} exposure_examples=4 sampling_examples=6")

if __name__ == "__main__":
    main()
