"""WM073: fixed printed weather-icon cards, not real observations."""
from fractions import Fraction as F
from itertools import product

MODEL = (F(1, 4), F(3, 4))
PARADOX = ((0, 20, 4), (1, 4, 3), (0, 4, 0), (1, 20, 13))

def expand(rows):
    cards = [[] for _ in MODEL]
    for i, n, k, missing in rows:
        cards[i].extend([1]*k + [0]*(n-k-missing) + [None]*missing)
    return tuple(cards)

def scan(rows):
    return tuple((len(cards), cards.count(1), cards.count(None))
                 for cards in expand(rows))

def grouped(rows):
    return tuple(tuple(sum(row[j] for row in rows if row[0] == i)
                       for j in (1, 2, 3)) for i in range(2))

def summary(n, k, m, p):
    if not n:
        return None
    return F(k,n)-p, F(k+m,n)-p

def all_completions(cards, p):
    n = len(cards)
    if not n:
        return None
    u = cards.count(None)
    vals = [F(cards.count(1)+sum(t),n)-p for t in product((0,1),repeat=u)]
    return min(vals), max(vals)

def main():
    allowable = [(n,k,m) for n in range(4) for k in range(n+1)
                 for m in range(n-k+1)]
    cases = 0
    for a,b,c in product(allowable, repeat=3):
        rows = [(0,*a),(0,*b),(1,*c)]
        left, right = scan(rows), grouped(rows)
        if left != right:
            raise ValueError("counts disagree")
        for t,s,p in zip(left,expand(rows),MODEL):
            if summary(*t,p) != all_completions(s,p):
                raise ValueError("bounds disagree")
        cases += 1
    paper = [(0,4,1,0),(1,4,3,0)]
    if tuple(summary(*t,p) for t,p in zip(grouped(paper),MODEL)) != ((0,0),(0,0)):
        raise ValueError("calibrated control failed")
    bad = [(0,4,0,0),(1,4,4,0)]
    if tuple(summary(*t,p) for t,p in zip(grouped(bad),MODEL)) != ((F(-1,4),)*2,(F(1,4),)*2):
        raise ValueError("cancelling residual control failed")
    a,b,c,d = (F(k,n) for _,n,k in PARADOX)
    x,y = F(7,24), F(13,24)
    if not (a>c and b>d and x<y):
        raise ValueError("Simpson reversal failed")
    print("finite missing-label bound comparisons:", 2*cases)
    print("Simpson strata:", a,b,c,d, "pooled:", x,y)
    print("complete/calibration, cancelling residual, empty and missing controls passed")

if __name__ == "__main__":
    main()
