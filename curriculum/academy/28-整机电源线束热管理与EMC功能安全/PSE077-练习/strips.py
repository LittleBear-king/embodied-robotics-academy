from itertools import combinations, product

PLACES = range(5)
SEGMENTS = tuple(combinations(PLACES,2))
SOURCES = (0,1)


def check(rows, window):
    if len(window)!=2:
        raise ValueError("invalid paper window")
    lo,hi = window
    if any(type(k) is not int or k not in PLACES for k in window) or lo>hi:
        raise ValueError("invalid paper window")
    for a,b,c in rows:
        if any(type(k) is not int or k not in PLACES for k in (a,b)) or not a<b:
            raise ValueError("invalid segment")
        if type(c) is not int or c not in SOURCES:
            raise ValueError("invalid color")
    return lo,hi


def by_cells(rows,window):
    lo,hi = check(rows,window)
    totals = [0]*4
    for x in range(lo,hi):
        mask = 0
        for a,b,c in rows:
            if a<=x<b:
                mask |= 1<<c
        totals[mask] += 1
    return tuple(totals)


def by_events(rows,window):
    lo,hi = check(rows,window)
    changes = {lo:[0,0], hi:[0,0]}
    for a,b,c in rows:
        x,y = max(lo,a),min(hi,b)
        if x<y:
            changes.setdefault(x,[0,0])[c] += 1
            changes.setdefault(y,[0,0])[c] -= 1
    totals = [0]*4
    active = [0,0]
    marks = sorted(changes)
    for x,y in zip(marks,marks[1:]):
        for c in SOURCES:
            active[c] += changes[x][c]
        mask = int(active[0]>0)+2*int(active[1]>0)
        totals[mask] += y-x
    return tuple(totals)


def require(condition,label):
    if not condition:
        raise RuntimeError(label)


def main():
    fixtures = [
        (((0,2,0),(2,4,1)),(0,4),(0,2,2,0)),
        (((0,3,0),(2,4,1)),(0,4),(0,2,1,1)),
        (((0,3,0),(1,2,0)),(0,4),(1,3,0,0)),
        (((0,1,1),(3,4,0)),(1,3),(2,0,0,0)),
        (((0,4,0),),(2,2),(0,0,0,0)),
    ]
    for rows,w,expected in fixtures:
        require(by_cells(rows,w)==by_events(rows,w)==expected,"worked proof")
    rows = tuple((a,b,c) for (a,b),c in product(SEGMENTS,SOURCES))
    cases = 0
    for pair in product(rows,repeat=2):
        for w in (*SEGMENTS,*((i,i) for i in PLACES)):
            x,y = w
            d = by_cells(pair,w)
            require(d==by_events(pair,w)==by_events(pair[::-1],w),"dual exact and order")
            require(sum(d)==y-x,"partition")
            cases += 1
    for row,w in [(((1,0,0),),(0,4)),(((0,5,1),),(0,4)),
                  (((0,1,2),),(0,4)), ((),(3,1))]:
        for f in (by_events,by_cells):
            try:
                f(row,w)
            except ValueError:
                pass
            else:
                raise RuntimeError("wrong classroom input")
    require(cases==6000,"finite total")
    print("PSE077 fictional pairs and windows=6000")
    print("worked=5 malformed=4 full partition and reverse-row equality")


if __name__ == "__main__":
    main()
