"""Fictional gallery ink-score rectangle, no equipment, tests or standards."""
from itertools import product
import json

TARGET = ((0,2),(1,3))


def by_worlds(observed, target):
    hits = {all(a <= v <= b for v,(a,b) in zip(point,target))
            for point in product(*(range(a,b+1) for a,b in observed))}
    return "within" if hits == {True} else "outside" if hits == {False} else "mixed"


def by_intervals(observed, target):
    pairs = tuple(zip(observed,target))
    if any(b<c or d<a for (a,b),(c,d) in pairs):
        return "outside"
    if all(c<=a and b<=d for (a,b),(c,d) in pairs):
        return "within"
    return "mixed"


def scope_claim(target_context, records):
    return records.get(target_context, "not-modelled")


def main():
    tests = (
        ("within", ((0,2),(1,3)), "within"),
        ("touch", ((-1,0),(3,4)), "mixed"),
        ("outside", ((-2,-1),(1,3)), "outside"),
        ("point", ((2,2),(3,3)), "within"),
        ("above", ((0,1),(4,4)), "outside"),
        ("partial", ((0,4),(1,2)), "mixed"),
    )
    report={}
    for tag, observed, expected in tests:
        if by_worlds(observed,TARGET)!=expected or by_intervals(observed,TARGET)!=expected:
            raise RuntimeError(tag)
        report[tag]=expected
    intervals=[(a,b) for a in range(-1,4) for b in range(a,4)]
    rectangles=tuple(product(intervals,repeat=2))
    for observed,target in product(rectangles,repeat=2):
        if by_worlds(observed,target)!=by_intervals(observed,target):
            raise RuntimeError((observed,target))
    # Margins alone lose joint constraints: this diagonal excludes the target.
    joint={(0,0),(1,1)}
    rectangle=((0,1),(0,1))
    single=((0,0),(1,1))
    if by_intervals(rectangle,single)!="mixed" or (0,1) in joint:
        raise RuntimeError("marginal extrusion")
    records={("school-a", "edition-a"): "within"}
    for query, expected in ((("school-a","edition-a"),"within"),
                            (("school-a","edition-b"),"not-modelled"),
                            (("school-b","edition-a"),"not-modelled")):
        if scope_claim(query,records)!=expected:
            raise RuntimeError(query)
    print(json.dumps({"cases":report,"finite_crosscheck":len(rectangles)**2,
        "new_scope":"not-modelled","joint_target_possible":False},sort_keys=True))


if __name__=="__main__":
    main()
