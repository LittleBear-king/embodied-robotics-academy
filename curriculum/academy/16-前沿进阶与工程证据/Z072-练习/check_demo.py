from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def alternate():
    for step, ds in product((1,2,3),product(range(4),repeat=4)):
        ar=tuple(d+step*i for i,d in enumerate(ds))
        inversions=sum(a>b for i,a in enumerate(ar) for b in ar[i+1:])
        states=[]
        for tick in range(13):
            got=[(ar[i],i) for i in range(4) if ar[i]<=tick]
            states.extend((max(got)[1],max(i for _,i in got)) if got else (None,None))
        ends=tuple(max(j*step+sum(d+1 for d in ds[j:i+1]) for j in range(i+1)) for i in range(4))
        delays=tuple(x-step*i for i,x in enumerate(ends))
        longest=max([0]+[j-i+1 for i in range(4) for j in range(i,4) if min(ds[i:j+1])>=2])
        yield ar+(inversions,)+tuple(states)+ends+delays+(longest,)


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,row)) for row in alternate()]
    expect=dict(schema="Z072-paper-v1",arrivals=[[0,5,4,9],[0,2,7,9]],inversions=[1,0],
        policies_at_5=[1,2],serial=[[[3,6,7,8],[3,4,3,2]],[[1,3,7,10],[1,1,3,4]]],
        sticky_three=["9/32","1/8"],clock=["97/10","57/10","3"],interval=["1","4","unknown_at_3"],
        lost=["missing","not_infinite_numeric_delay"],grid_count=len(rows),
        grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=expect:
        raise SystemExit("report mismatch")
    print(f"PASS {len(rows)} independent batch-state and cumulative completion rows")


if __name__=="__main__":
    main()
