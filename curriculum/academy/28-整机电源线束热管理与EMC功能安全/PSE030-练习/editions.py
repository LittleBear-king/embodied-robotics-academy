"""Fictional library-edition witness comparisons; no equipment or external data."""
from itertools import product
import json


def worlds(vector):
    return product(*[(0, 1) if v is None else (v,) for v in vector])


def enumerate_difference(a,b):
    if len(a) != len(b):
        raise ValueError("different fictional domains")
    return sorted({sum(x != y for x,y in zip(av,bv))
                   for av in worlds(a) for bv in worlds(b)})


def bounds(a,b):
    if len(a) != len(b):
        raise ValueError("different fictional domains")
    mismatches = uncertain = 0
    for x,y in zip(a,b):
        if x is None or y is None:
            uncertain += 1
        elif x != y:
            mismatches += 1
    return list(range(mismatches,mismatches + uncertain + 1))


def main():
    tests = (
        ("all_explicit", (1,0,1),(1,0,1),[0]),
        ("part_unknown",(1,0,None),(1,0,1),[0,1]),
        ("mismatch_survives",(0,0,None),(1,0,1),[1,2]),
        ("both_missing",(0,None,None),(0,None,None),[0,1,2]),
        ("empty_counts",(),(),[0]),
        ("every_context_differs",(1,0,1),(0,1,0),[3]),
    )
    output={}
    for name,a,b,expected in tests:
        if enumerate_difference(a,b)!=expected or bounds(a,b)!=expected:
            raise RuntimeError(name)
        output[name]=expected
    vectors = tuple(product((None,0,1),repeat=3))
    for a,b in product(vectors,repeat=2):
        if enumerate_difference(a,b)!=bounds(a,b):
            raise RuntimeError((a,b))
    for method in (enumerate_difference,bounds):
        try:
            method((1,), (1,0))
        except ValueError:
            continue
        raise RuntimeError("mixed-domain acceptance")
    print(json.dumps({"cases":output,"paired_crosscheck":len(vectors)**2,
                      "mixed_domain":"rejected"},sort_keys=True))


if __name__=="__main__":
    main()
