from fractions import Fraction as F
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def candidate(load,gain,knee,slope):
    return gain*load+slope*max(F(0),load-knee)


def reference(load,gain,knee,curvature):
    return gain*load+curvature*max(F(0),load-knee)**2


def judge(r,u,tol):
    lo,hi=r-u,r+u
    if lo>=-tol and hi<=tol: return "pass"
    if hi < -tol or lo > tol: return "fail"
    return "unknown"


def grid():
    for load,k,g,c,s,u,t in product(range(8),range(1,5),range(1,4),
        (F(1,2),F(1),F(2)),(F(0),F(1),F(2)),(F(0),F(1,4)),(F(1,2),F(1))):
        a=candidate(F(load),g,k,s)
        b=reference(F(load),g,k,c)
        r=b-a
        yield a,b,r,judge(r,u,t)


def main():
    out=Path(sys.argv[1]);out.mkdir()
    load=(F(0),F(1),F(2),F(3),F(4))
    truth=tuple(reference(x,2,2,1) for x in load)
    predictions=[tuple(candidate(x,2,2,s) for x in load) for s in (0,1)]
    ra,rb=(tuple(y-x for x,y in zip(p,truth)) for p in predictions)
    def render(s):return list(map(str,s))
    rows=list(grid())
    data=dict(schema="Z075-paper-v1",load=render(load),reference=render(truth),
        predictions=[render(p) for p in predictions],residuals=[render(ra),render(rb)],
        external_mae=render(sum(map(abs,r[3:]))/2 for r in (ra,rb)),
        tolerance=[judge(r,F(1,4),F(1)) for r in ra],
        lever_proxy=render(F(2)*x for x in (1,3)),
        scope=["common_support","common_support","common_support","extrapolation","extrapolation"],
        unknown=["real_capacity","unseen_profiles"],
        grid_count=len(rows),grid_digest=sha256("".join(";".join(map(str,r))+"\n" for r in rows).encode()).hexdigest())
    (out/"report.json").write_text(json.dumps(data,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
