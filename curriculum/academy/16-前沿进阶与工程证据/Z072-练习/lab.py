from fractions import Fraction as F
from itertools import product
from hashlib import sha256
from pathlib import Path
import json
import sys


def arrival(delays, step):
    arrivals=[step*i+d for i,d in enumerate(delays)]
    order=sorted(range(len(delays)),key=lambda i:(arrivals[i],i))
    inversions=sum(order[i]>order[j] for i in range(len(order)) for j in range(i+1,len(order)))
    out=[]
    newest=None
    last=None
    for tick in range(13):
        for i in order:
            if arrivals[i]==tick:
                last=i
                newest=i if newest is None else max(i,newest)
        out.extend((last,newest))
    return tuple(arrivals), inversions, tuple(out)


def service(lengths, step):
    c=0
    end=[]
    for i,s in enumerate(lengths):
        c=max(c,i*step)+s
        end.append(c)
    return tuple(end), tuple(c-step*i for i,c in enumerate(end))


def runs(seq):
    cur=peak=0
    for x in seq:
        cur=cur+1 if x else 0
        peak=max(peak,cur)
    return peak


def grid():
    for step, ds in product((1,2,3),product(range(4),repeat=4)):
        ar, inv, hist=arrival(ds,step)
        co, de=service(tuple(x+1 for x in ds),step)
        yield ar+(inv,)+hist+co+de+(runs([x>=2 for x in ds]),)


def main():
    out=Path(sys.argv[1])
    out.mkdir()
    a=arrival((0,3,0,3),2)
    c=arrival((0,0,3,3),2)
    r=F(11,10)*7+2
    rows=list(grid())
    digest=sha256("".join(";".join(map(str,row))+"\n" for row in rows).encode()).hexdigest()
    result=dict(schema="Z072-paper-v1", arrivals=[a[0],c[0]], inversions=[a[1],c[1]],
          policies_at_5=list(a[2][10:12]), serial=[service((3,3,1,1),2),service((1,1,3,3),2)],
          sticky_three=[str(F(1,2)*F(3,4)**2),str(F(1,2)**3)], clock=list(map(str,(r,r-4,(r-2)*F(10,11)-4))),
          interval=["1","4","unknown_at_3"], lost=["missing","not_infinite_numeric_delay"],
          grid_count=len(rows),grid_digest=digest)
    (out/"report.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
