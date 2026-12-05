from fractions import Fraction as F
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def recurrence(x,v,a,h,n,mode):
    for _ in range(n):
        if mode=="explicit": x+=h*v
        if mode=="exact": x+=h*v+a*h*h/2
        v+=a*h
        if mode=="implicit": x+=h*v
    return x,v


def avg(x,v,a,h,n):
    for _ in range(n):
        after=v+a*h
        x+=(v+after)*h/2
        v=after
    return x,v


def grid():
    for x,v,a,h,n,bias in product(range(-2,3),range(-2,3),range(-2,3),(F(1,2),F(1)),range(1,5),(-1,0,1)):
        x,v,a=F(x),F(v),F(a)
        true=recurrence(x,v,a,h,n,"exact")
        wrong=recurrence(x,v,a+bias,h,n,"exact")
        mirror=avg(x,v,a+bias,h,n)
        ex=recurrence(x,v,a,h,n,"explicit")
        im=recurrence(x,v,a,h,n,"implicit")
        invariant=wrong[1]**2-2*a*(wrong[0]-x)-v*v
        yield (*true,*wrong,*mirror,ex[0],im[0],invariant)


def main():
    out=Path(sys.argv[1]);out.mkdir()
    initial=(F(1),F(2))
    fixed=(*initial,F(-2),F(1,2),4)
    wet=(*initial,F(-1),F(1,2),4)
    exact=recurrence(*fixed,"exact")
    p=recurrence(*wet,"exact")
    q=avg(*wet)
    render=lambda s:list(map(str,s))
    all_rows=list(grid())
    data=dict(schema="Z079-paper-v1",reference=render(exact),common_a=render(p),common_b=render(q),
        common_delta=render(a-b for a,b in zip(p,q)),reference_delta=render(a-b for a,b in zip(p,exact)),
        explicit=render(recurrence(*fixed,"explicit")),semi_implicit=render(recurrence(*fixed,"implicit")),
        fine=render(recurrence(*initial,F(-2),F(1,4),8,"explicit")),
        masquerade_final=render((p[0]-2,p[1])),
        masquerade_early=render((recurrence(*initial,F(-1),F(1,2),2,"exact")[0]-2,
                                 recurrence(*initial,F(-2),F(1,2),2,"exact")[0])),
        invariant_biased=["0","4"],unknown=["real_validation","shared_sources_not_checked_elsewhere"],
        grid_count=len(all_rows),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in all_rows).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(data,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
