"""Purely synthetic count-axis replay; no clock reads or device operations."""
from fractions import Fraction as Q
from itertools import product, accumulate

def overlap(segments, start, end):
    total = Q(0)
    floor = 0
    for length, rate in segments:
        ceiling = floor + length
        count = max(0, min(end, ceiling) - max(start, floor))
        if count:
            if rate is None:
                return None
            total += Q(count, rate)
        floor = ceiling
    return total

def by_edge(segments, start, end):
    strips = [None if rate is None else Q(1, rate)
              for length, rate in segments for _ in range(length)]
    strip = strips[start:end]
    if None in strip:
        return None
    points = tuple(accumulate(strip, initial=Q(0)))
    return points[-1]

def verdict(duration, budget):
    if duration is None:
        return "unknown"
    if duration > budget:
        return "late"
    return "within"

def reference(duration, budget):
    if duration is None:
        return "unknown"
    common = duration.numerator * budget.denominator - budget.numerator * duration.denominator
    return {False: "within", True: "late"}[common > 0]

def need(flag, details):
    if not flag:
        raise RuntimeError(details)

def main():
    s = ((8,2),(4,4))
    u = ((2,2),(3,None),(2,4))
    anchors = (
      (s,0,12,Q(4),Q(5),"late"),
      (s,8,12,Q(1),Q(1),"within"),
      (s,6,10,Q(3,2),Q(3,2),"within"),
      (s,8,8,Q(0),Q(0),"within"),
      (s,0,8,Q(4),Q(4),"within"),
      (u,1,3,Q(5),None,"unknown"),
      (u,5,7,Q(1,2),Q(1,2),"within"),
      (u,3,3,Q(0),Q(0),"within"),
    )
    for segments, a, b, budget, ans, state in anchors:
        need(overlap(segments,a,b) == by_edge(segments,a,b) == ans, ("anchor",a,b))
        need(verdict(ans,budget) == reference(ans,budget) == state, ("label",a,b))
    count = 0
    menu = tuple(product((1,2,3),(None,1,2,4)))
    budgets = (Q(0), Q(1,4), Q(1,2), Q(1), Q(2))
    for size in (1,2,3):
        for segments in product(menu,repeat=size):
            n = sum(x[0] for x in segments)
            for a in range(n+1):
                for b in range(a,n+1):
                    seen = overlap(segments,a,b)
                    expected = by_edge(segments,a,b)
                    need(seen == expected, ("duration",segments,a,b))
                    for budget in budgets:
                        need(verdict(seen,budget) == reference(expected,budget),
                             ("classification",segments,a,b,budget))
                        count += 1
                    for mid in range(a,b+1):
                        left,right = overlap(segments,a,mid),overlap(segments,mid,b)
                        split = None if left is None or right is None else left + right
                        need(split == seen, ("split",segments,a,b,mid))
    print(f"anchors={len(anchors)} budget_checks={count}")
    print(f"piecewise={overlap(s,0,12)} all-last-rate={Q(12,4)} budget=4")
if __name__ == "__main__":
    main()
