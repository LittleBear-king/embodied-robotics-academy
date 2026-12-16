"""Fictional text-column alignment, not physical adjustment."""
from fractions import Fraction as F
from itertools import product
import json

GRID = tuple(F(i, 2) for i in range(-6, 7))


def enumerate_grid(records):
    return [shift for shift in GRID if all(
        low <= a + shift and b + shift <= high
        for a,b,low,high in records
    )]


def intersect(records):
    low = max((target_lo - actual_lo for actual_lo,_,target_lo,_ in records),
              default=GRID[0])
    high = min((target_hi - actual_hi for _,actual_hi,_,target_hi in records),
               default=GRID[-1])
    return max(low, GRID[0]), min(high, GRID[-1])


def select_grid(records):
    low,high = intersect(records)
    return [shift for shift in GRID if low <= shift <= high]


def main():
    tests = (
        ("shared_close", ((0,1,1,3),(2,2,2,3)), [1]),
        ("opposed", ((0,1,1,3),(2,2,0,2)), []),
        ("too_wide", ((0,3,0,2),), []),
        ("grid_gap", ((0,0,F(1,8),F(3,8)),), []),
        ("empty", (), list(GRID)),
        ("zero", ((0,0,0,0),), [0]),
        ("largest_outside", ((0,0,4,5),), []),
    )
    out={}
    for name, rows, expected in tests:
        got = enumerate_grid(rows)
        if got != expected or got != select_grid(rows):
            raise RuntimeError(name)
        out[name] = {"grid":list(map(str,got)),
                     "bounded_interval":list(map(str,intersect(rows)))}
    intervals = [(a,b) for a in range(-1,2) for b in range(a,2)]
    rows = [(*a,*b) for a,b in product(intervals, repeat=2)]
    for pair in product(rows, repeat=2):
        if enumerate_grid(pair) != select_grid(pair):
            raise RuntimeError(pair)
    print(json.dumps({"cases":out,"finite_crosscheck":len(rows)**2},sort_keys=True))


if __name__=="__main__":
    main()
