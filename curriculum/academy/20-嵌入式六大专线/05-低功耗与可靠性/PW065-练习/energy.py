"""Exact offline paper model of constant-C cells; does not touch any circuit."""
from fractions import Fraction as Q
from itertools import product

def analytic(c,v0,r,cells):
    spent=Q(0)
    heat=Q(0)
    minima=[Q(v0)]
    for duration,draw in cells:
        spent+=duration*draw
        heat+=duration*r*draw**2
        minima.append(v0-spent/c-r*draw)
    end=v0-spent/c
    release=c*(v0**2-end**2)/2
    return end,min(minima),release,heat,release-heat

def independent(c,v0,r,cells):
    v=Q(v0)
    low=v
    into_load=Q(0)
    into_resistance=Q(0)
    for span,i in cells:
        for _ in range(span):
            start=v-i*r
            v-=i/c
            finish=v-i*r
            low=min(low,start,finish)
            into_load+=(start+finish)*i/2
            into_resistance+=(i*r)*i
    return v,low,into_load+into_resistance,into_resistance,into_load

def need(flag,case):
    if not flag:
        raise RuntimeError(case)

def main():
    a=Q(2),Q(8),Q(1)
    fast=((1,Q(3)),(1,Q(1)))
    slow=fast[::-1]
    anchors=(
       (a,(),(Q(8),Q(8),Q(0),Q(0),Q(0))),
       (a,((1,Q(0)),),(Q(8),Q(8),Q(0),Q(0),Q(0))),
       ((Q(2),Q(8),Q(0)),((1,Q(2)),),(Q(7),Q(7),Q(15),Q(0),Q(15))),
       (a,((1,Q(2)),),(Q(7),Q(5),Q(15),Q(4),Q(11))),
       (a,fast,(Q(6),Q(7,2),Q(28),Q(10),Q(18))),
       (a,slow,(Q(6),Q(3),Q(28),Q(10),Q(18))),
    )
    for args,cells,expected in anchors:
        need(analytic(*args,cells)==independent(*args,cells)==expected, (args,cells))
    menu=tuple(product((1,2),map(Q,range(4))))
    total=0
    for c,v,r in product(map(Q,(2,3)),map(Q,(16,17)),(Q(0),Q(1,2),Q(1))):
        for n in range(5):
            for cells in product(menu,repeat=n):
                result=analytic(c,v,r,cells)
                need(result==independent(c,v,r,cells),(c,v,r,cells))
                need(result[2]==result[3]+result[4] and result[1]>=0,("balance",cells))
                total+=1
    a_min=analytic(*a,fast)[1]
    b_min=analytic(*a,slow)[1]
    need(a_min>=Q(13,4)>b_min,("threshold",a_min,b_min))
    print(f"anchors={len(anchors)} grid={total} hardware=not-run")
    print(f"same released=28 heat=10 load=18; min high-first={a_min} high-last={b_min}; limit=13/4")
if __name__ == "__main__":
    main()
