from itertools import product

import numpy as np


KEY = ("paper", 1, "grid")
TARGET = (4, 8)
DOMAIN = (0, 12)
REQUIRED = {"A", "B"}


def inspect(records):
    seen = {}
    for source, key, lo, hi in records:
        if key != KEY or source not in REQUIRED or type(lo) is not int or type(hi) is not int:
            return None
        if lo > hi or (source in seen and seen[source] != (lo,hi)):
            return None
        seen[source] = (lo,hi)
    return seen


def bounds(records):
    found = inspect(records)
    if found is None:
        return "reject", (), ()
    missing = tuple(sorted(REQUIRED-found.keys()))
    lo = max([DOMAIN[0]] + [a for a,_ in found.values()])
    hi = min([DOMAIN[1]] + [b for _,b in found.values()])
    pts = tuple(range(lo,hi+1))
    if not pts:
        return "conflict", pts, missing
    if missing:
        return "missing", pts, missing
    if TARGET[0] <= lo <= hi <= TARGET[1]:
        return "in",pts,missing
    if hi < TARGET[0] or lo > TARGET[1]:
        return "out",pts,missing
    return "unknown",pts,missing


def direct(records):
    found = inspect(records)
    if found is None:
        return "reject", (), ()
    grid = np.arange(DOMAIN[0],DOMAIN[1]+1)
    mask = np.ones(grid.shape,bool)
    for lo,hi in found.values():
        mask &= (grid>=lo) & (grid<=hi)
    vals = grid[mask]
    pts = tuple(vals.tolist())
    missing = tuple(sorted(REQUIRED-found.keys()))
    if not pts:
        return "conflict",pts,missing
    if missing:
        return "missing",pts,missing
    inside = (vals>=TARGET[0]) & (vals<=TARGET[1])
    status = "in" if inside.all() else "unknown" if inside.any() else "out"
    return status,pts,missing


def rec(src,a,b,key=KEY):
    return src,key,a,b


def need(test,name):
    if not test:
        raise RuntimeError(name)


def main():
    intervals = [None] + [(a,b) for a,b in product(range(-1,14),repeat=2) if a <= b]
    count = 0
    for a,b in product(intervals,repeat=2):
        data = tuple(rec(s,*ab) for s,ab in zip(("A","B"),(a,b)) if ab is not None)
        expect = bounds(data)
        need(expect == direct(data) == direct(data[::-1]), data)
        count += 1
    controls = (
        ((rec("A",2,6),rec("B",4,7)),("in",(4,5,6),())),
        ((rec("A",9,12),rec("B",9,11)),("out",(9,10,11),())),
        ((rec("A",2,6),rec("B",3,5)),("unknown",(3,4,5),())),
        ((rec("A",2,3),rec("B",7,8)),("conflict",(),())),
        ((rec("A",4,8),)*5,("missing",(4,5,6,7,8),("B",))),
        ((rec("A",5,6),rec("A",6,7)),("reject",(),())),
        ((rec("A",6,7),rec("B",6,7,("paper",2,"grid"))),("reject",(),())),
        ((rec("A",6,7),rec("C",6,7)),("reject",(),())),
        ((rec("A",8,4),),("reject",(),())),
        ((rec("A",13,14),),("conflict",(),("B",))),
    )
    for data,expect in controls:
        need(bounds(data) == direct(data) == expect,data)
    print(f"paper only: {count} finite card combinations and {len(controls)} fixed controls")
    print("endpoint certificate and NumPy candidate masks agree")


if __name__ == "__main__":
    main()
