from pathlib import Path
from fractions import Fraction as F
from itertools import product
from hashlib import sha256
import json
import sys


def pair(a,b,d,ca,cb):
    ab=(a,b+d+cb)
    ba=(b,a+d+ca)
    delta_ab=ab[1]-ab[0]
    delta_ba=ba[0]-ba[1]
    return (*ab,*ba,delta_ab,delta_ba,(delta_ab+delta_ba)/2)


def interval(d,u,v,l):
    lo=d-u-v
    hi=d+u+v
    return "pass" if lo>=-l and hi<=l else "fail" if lo>l or hi< -l else "unknown"


def grid():
    for a,b,d,ca,cb in product(range(1,5),range(1,5),range(-2,3),(F(0),F(1,2)),(F(0),F(1,2))):
        t=pair(F(a),F(b),d,ca,cb)
        yield (*t,interval(t[-1],F(1,4),F(1,4),F(1,2)))


def main():
    out=Path(sys.argv[1]);out.mkdir()
    data=list(grid())
    render=lambda v:list(map(str,v))
    res=dict(schema="Z085-paper-v1",balanced=render(pair(F(4),F(5),1,F(0),F(0))),
        carry=render(pair(F(4),F(5),1,F(0),F(1,2))),
        independent=["-1/4","3/4",interval(F(1,4),F(1,4),F(1,4),F(1,2))],
        shared=["1/4","1/4",interval(F(1,4),F(0),F(0),F(1,2))],
        same_numerals=["1","1"],decoded=["1","-1"],open=["missing_pair","real_interchangeability"],
        grid_count=len(data),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in data).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(res,sort_keys=True,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":main()
