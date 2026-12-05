from itertools import combinations, product
from fractions import Fraction as Q

def by_range(ts, a, b, width):
    selected = []
    for left in range(a, b, width):
        upper = min(left + width, b)
        selected.append(next((i for i, t in enumerate(ts) if left <= t < upper), None))
    return tuple(selected)

def by_scatter(ts, a, b, width):
    winners = [None] * ((b-a+width-1)//width)
    for i in range(len(ts)-1, -1, -1):
        t = ts[i]
        if a <= t < b:
            winners[(t-a)//width] = i
    return tuple(winners)

def cadence(ts):
    return tuple(y-x for x,y in zip(ts,ts[1:]))

def require(p, detail):
    if not p:
        raise SystemExit(str(detail))

def main():
    ts = (0, 1, 4, 5, 9, 12)
    selection = ts[::2]
    require(selection == (0, 4, 9), selection)
    require(cadence(selection) == (4, 5), cadence(selection))
    require(cadence((0, 4, 8)) == (4,4), "ordinal rewrite")
    require(by_range(ts, 0, 15, 3) == (0, 2, None, 4, 5), "grid labels")
    require(by_range(ts, 0, 12, 4) == (0, 2, 4), "endpoint")
    require(by_range((0,1,4,5,9), 0, 10, 3) == (0,2,None,4), "partial cell")
    vals = (0, 0, 2, 0, 7, 0)
    require(Q(vals[4]-vals[2], ts[4]-ts[2]) == 1, "source secant")
    require(Q(vals[4]-vals[2], 8-4) == Q(5,4), "rewritten secant")
    require(max((0,7,0)[::2]) == 0 and max((0,7,0)) == 7, "missed pulse")
    count=0
    for n in range(1,6):
        for source in combinations(range(-2, 9), n):
            for a,d,w in product((-2,0,2),(1,3,5,8),(1,2,3,5)):
                b=a+d
                l=by_range(source,a,b,w)
                r=by_scatter(source,a,b,w)
                require(l == r, (source,a,b,w,l,r))
                require(all(x<y for x,y in zip(tuple(i for i in l if i is not None),tuple(i for i in l if i is not None)[1:])), l)
                count+=1
    require(count == 49104, count)
    print("9 anchors; 49104 cells; bucket search == independent index scatter")
    print("source dt=(4,5); rewritten dt=(4,4); secants=1 and 5/4; missing bucket=None")

if __name__ == "__main__":
    main()
