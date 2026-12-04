"""LR026: two independent paper-grid witnesses; no external data or robot interfaces."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
from math import floor
import json

N=8
W,H=7,5


def require(ok,why):
    if not ok:
        raise ValueError(why)


def index(i,j):
    return j*W+i if 0<=i<W and 0<=j<H else None


def cell_type(i,j,version):
    if j!=2:
        return "blocked"
    if i==3 and version=="unknown-middle":
        return "unknown"
    return "clear"


def classify(blocked,unknown,out):
    return {"verdict":"blocked" if blocked else "outside" if out else
            "unknown" if unknown else "clear",
            "blocked":sorted(blocked),"unknown":sorted(unknown),"outside":out}


def analytical(x0,x1,y,r,version):
    xmin,xmax,ymin,ymax=x0-r,x1+r,y-r,y+r
    out=not (0<=xmin<=xmax<=W*N and 0<=ymin<=ymax<=H*N)
    seen={"blocked":set(),"unknown":set(),"clear":set()}
    for i,j in product(range(W),range(H)):
        if max(xmin,i*N)<=min(xmax,(i+1)*N) and max(ymin,j*N)<=min(ymax,(j+1)*N):
            seen[cell_type(i,j,version)].add((i,j))
    return classify(seen["blocked"],seen["unknown"],out)


def generated(x0,x1,y,r,version):
    # Independently witness membership by adding individual center/footprint points.
    points={(cx+dx,y+dy) for cx,dx,dy in product(range(x0,x1+1),
                                                range(-r,r+1),range(-r,r+1))}
    seen={"blocked":set(),"unknown":set(),"clear":set()}
    outside=False
    for x,yy in points:
        if x<0 or x>W*N or yy<0 or yy>H*N:
            outside=True
        i,rem=divmod(x,N)
        j,rym=divmod(yy,N)
        for a,b in product((i-1,i) if rem==0 else (i,),
                           (j-1,j) if rym==0 else (j,)):
            if index(a,b) is not None:
                seen[cell_type(a,b,version)].add((a,b))
    return classify(seen["blocked"],seen["unknown"],outside)


def compare(*args):
    direct=analytical(*args)
    independent=generated(*args)
    require(direct==independent,("disagree",args))
    return direct


def report():
    examples={"bare":compare(12,36,20,2,"clear"),
              "one_margin":compare(12,36,20,3,"clear"),
              "two_margins":compare(12,36,20,4,"clear"),
              "middle_unknown":compare(12,36,20,2,"unknown-middle"),
              "both":compare(12,36,20,4,"unknown-middle"),
              "outside":compare(1,4,20,2,"clear")}
    require([d["verdict"] for d in examples.values()]==
            ["clear","clear","blocked","unknown","blocked","outside"],"policy")
    require(examples["both"]["unknown"]==[(3,2)] and
            len(examples["two_margins"]["blocked"])==12,"boundary witnesses")
    n=0
    for q in product((1,12),(36,55),(18,19,20,21,22),range(5),("clear","unknown-middle")):
        compare(*q)
        n+=1
    require(n==200,"sweep scope")
    g=(F(3,2),F(5,2))
    world=10-g[1],20+g[0]
    back=floor(world[1]-20),floor(10-world[0])
    require(world==(F(15,2),F(43,2)) and back==(1,2) and index(*back)==15,
            "rotated origin")
    require(floor(F(-1,8))==-1 and index(7,0) is None and index(0,1)==7,"index boundaries")
    # Independent continuous diagonal witness: both blocked cells include (1,1).
    corner=(F(1),F(1))
    blocks=((0,1),(1,0))
    require(all(i<=corner[0]<=i+1 and j<=corner[1]<=j+1 for i,j in blocks),"closed corner")
    return {"examples":examples,"sweeps":n,"world_center":world,"index_back":back,
            "diagonal_witness":corner}


def main():
    p=ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),sort_keys=True,default=str,separators=(",",":")))


if __name__=="__main__":
    main()
