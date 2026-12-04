import argparse
import itertools
import json
from fractions import Fraction as F


def require(condition,label):
    if not condition:
        raise ValueError(label)


def covariance(rows,sample=False):
    n=len(rows)
    require(n>(1 if sample else 0),"undefined denominator")
    xbar=F(sum(x for x,_ in rows),n)
    ybar=F(sum(y for _,y in rows),n)
    c=F(n-int(sample))
    xy=sum((x-xbar)*(y-ybar) for x,y in rows)/c
    vx=sum((x-xbar)**2 for x,y in rows)/c
    vy=sum((y-ybar)**2 for x,y in rows)/c
    return ((vx,xy),(xy,vy))


def by_pairs(rows):
    p=list(itertools.combinations(rows,2))
    n=len(rows)**2
    vx=F(sum((x-u)**2 for (x,y),(u,v) in p),n)
    vy=F(sum((y-v)**2 for (x,y),(u,v) in p),n)
    xy=F(sum((x-u)*(y-v) for (x,y),(u,v) in p),n)
    return ((vx,xy),(xy,vy))


def enc(matrix):
    return [[str(x) for x in row] for row in matrix]


def run():
    base=((-2,-1),(-1,-2),(1,2),(2,1))
    flipped=tuple((x,-y) for x,y in base)
    rotated=tuple((-y,x) for x,y in base)
    translated=tuple((x+14,y-11) for x,y in base)
    ca=covariance(base); cs=covariance(base,True); cb=covariance(flipped)
    require(ca==((F(5,2),2),(2,F(5,2))) and ca==covariance(translated),"paper anchor")
    require(cb==((F(5,2),-2),(-2,F(5,2))) and cb==covariance(rotated),"pairing and basis")
    require(cs==((F(10,3),F(8,3)),(F(8,3),F(10,3))),"sample scales")
    sums=covariance(tuple((x+y,x-y) for x,y in base))
    require(sums==((9,0),(0,1)),"combined uncertainty")
    nonlinear=tuple((x,x*x) for x in range(-2,3))
    require(covariance(nonlinear)[0][1]==0 and len({y for x,y in nonlinear})>1,
            "dependent not linear")
    lo=list(itertools.product((-3,-1),repeat=2))
    hi=list(itertools.product((1,3),repeat=2))
    require(covariance(lo)[0][1]==covariance(hi)[0][1]==0 and
            covariance(lo+hi)[0][1]==4,"group mixing")
    cells=0
    for rows in itertools.product(tuple(itertools.product((-1,0,1),repeat=2)),repeat=3):
        got=covariance(rows)
        require(got==by_pairs(rows),"pair enumeration")
        require(got[0][0]*got[1][1]>=got[0][1]**2,"positive semidefinite")
        cells+=1
    rejected=0
    for rows,mode in (((),False),(((1,2),),True)):
        try:
            covariance(rows,mode)
        except ValueError as exc:
            require(str(exc)=="undefined denominator","wrong rejection")
            rejected+=1
        else:
            raise ValueError("missing rejection")
    return {"population":enc(ca),"sample":enc(cs),"flipped":enc(cb),
            "sum_difference":enc(sums),"nonlinear_cov":str(covariance(nonlinear)[0][1]),
            "pooled_cov":str(covariance(lo+hi)[0][1]),"grid":cells,"rejects":rejected,
            "real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
