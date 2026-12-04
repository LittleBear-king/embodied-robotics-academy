import argparse
import itertools
import json
from fractions import Fraction as F


def require(condition,label):
    if not condition:
        raise ValueError(label)


def fit(rows):
    require(len(rows)>=2,"not enough rows")
    xbar=F(sum(x for x,_ in rows),len(rows))
    ybar=F(sum(y for _,y in rows),len(rows))
    denom=sum((x-xbar)**2 for x,_ in rows)
    if denom==0:
        return "nonunique",None,ybar
    slope=sum((x-xbar)*(y-ybar) for x,y in rows)/denom
    return "unique",(ybar-slope*xbar,slope),None


def residual(rows,line):
    a,b=line
    return tuple(y-a-b*x for x,y in rows)


def sse(rows,line):
    return sum(e*e for e in residual(rows,line))


def run():
    rows=((0,1),(1,2),(2,2),(3,5))
    status,line,unused=fit(rows)
    require(status=="unique" and line==(F(7,10),F(6,5)),"known optimum")
    a,b=line
    # Independent uncentered equations: 4a+6b=10 and 6a+14b=21.
    independent=((10*14-6*21)*F(1,20),(4*21-6*10)*F(1,20))
    require(line==independent,"normal equations")
    r=residual(rows,line)
    require(r==(F(3,10),F(1,10),F(-11,10),F(7,10)) and sum(r)==0
            and sum(x*e for (x,_),e in zip(rows,r))==0,"orthogonality")
    best=sse(rows,line)
    chord=sse(rows,(1,F(4,3)))
    require(best==F(9,5) and chord==F(26,9),"endpoint counterexample")
    grid=0
    for da,db in itertools.product(range(-6,7),repeat=2):
        shift=(F(da,10),F(db,10))
        trial=(a+shift[0],b+shift[1])
        extra=sum((shift[0]+shift[1]*x)**2 for x,_ in rows)
        require(sse(rows,trial)==best+extra and (extra==0)==(da==db==0),"exact loss difference")
        grid+=1
    const=((2,1),(2,3))
    require(fit(const)==("nonunique",None,2),"rank deficient")
    require(sse(const,(2,0))==sse(const,(0,1))==2,"nonunique witness")
    shifted=tuple((x+10**9,y) for x,y in rows)
    require(fit(shifted)[1]==(a-b*10**9,b),"origin shift")
    outlier=rows[:-1]+((3,9),)
    require(fit(outlier)[1]==(F(-1,10),F(12,5)),"squared loss sensitivity")
    holdout=F(4)-(a+4*b)
    require(holdout==F(-3,2),"held-out mismatch")
    try:
        fit(((1,2),))
    except ValueError as exc:
        require(str(exc)=="not enough rows","wrong rejection")
    else:
        raise ValueError("missing rejection")
    return {"line":[str(a),str(b)],"residual":[str(x) for x in r],
            "sse":str(best),"chord_sse":str(chord),"rank_case":"nonunique",
            "rank_observed_prediction":"2","holdout_residual":str(holdout),
            "perturbed_slope":"12/5","grid":grid,"rejects":1,"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
