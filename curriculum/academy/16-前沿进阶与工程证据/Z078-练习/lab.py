from fractions import Fraction as F
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def ledger(p,dt,eta,regen,aux):
    pos=neg=F(0)
    source_in=source_back=F(0)
    for x in p:
        if x>=0:
            pos+=x*dt
            source_in+=x*dt/eta
        else:
            neg-=x*dt
            source_back-=x*dt*regen
        source_in+=aux*dt
    mechanical=pos-neg
    net=source_in-source_back
    return pos,neg,mechanical,pos+neg,source_in,source_back,net,net-mechanical


def grid():
    for p,eta,r,a,dt in product(product((-2,0,2),repeat=4),
            (F(1,2),F(4,5),F(1)),(F(0),F(1,2),F(1)),(F(0),F(1,4)),(F(1,2),F(1))):
        yield ledger(p,dt,eta,r,a)


def main():
    out=Path(sys.argv[1]);out.mkdir()
    error=(0,1,-1,0)
    power=tuple(x*y for x,y in zip((2,3,-3,4),(1,2,1,0)))
    render=lambda s:list(map(str,s))
    seq=list(grid())
    res=dict(schema="Z078-paper-v1",error=render(error),mae=str(F(sum(map(abs,error)),len(error))),
       power=render(power),a=render(ledger(power,F(1),F(4,5),F(1,2),F(1,4))),
       b=render(ledger(power,F(1),F(1,2),F(0),F(1,4))),
       squares=render(sum(x*x for x in v) for v in ((1,1,1,1),(2,2,0,0))),
       charge=render(sum(v) for v in ((1,1,1,1),(2,2,0,0))),
       missing=["true_electrical_energy","source_storage_state"],
       grid_count=len(seq),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in seq).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(res,sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
