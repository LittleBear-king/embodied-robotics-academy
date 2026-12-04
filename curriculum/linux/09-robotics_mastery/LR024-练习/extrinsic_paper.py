"""LR024: independent exact point-pair solve and finite classroom witnesses."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json

PROPER = ((1,0,0,1), (0,-1,1,0), (-1,0,0,-1), (0,1,-1,0))
IMPROPER = ((1,0,0,-1), (0,1,1,0), (-1,0,0,1), (0,-1,-1,0))


def require(ok, why):
    if not ok:
        raise ValueError(why)


def add(p,q):
    return tuple(x+y for x,y in zip(p,q))


def sub(p,q):
    return tuple(x-y for x,y in zip(p,q))


def action(r,p):
    a,b,c,d = r
    x,y = p
    return a*x+b*y,c*x+d*y


def det2(p,q):
    return p[0]*q[1]-p[1]*q[0]


def norm2(p):
    return sum(x*x for x in p)


def move(model,p):
    r,t = model
    return add(action(r,p),t)


def inv(model):
    (a,b,c,d),t = model
    rt = a,c,b,d
    return rt,action(rt,(-t[0],-t[1]))


def two_points(src,dst):
    if len(src)<2 or len(dst)<2:
        return "underconstrained",None
    u,v = sub(src[1],src[0]),sub(dst[1],dst[0])
    d,e = norm2(u),norm2(v)
    if d!=e:
        return "inconsistent",None
    if d==0:
        return "underconstrained",None
    co = F(sum(x*y for x,y in zip(u,v)),d)
    si = F(det2(u,v),d)
    r = co,-si,si,co
    t = sub(dst[0],action(r,src[0]))
    return "unique",(r,t)


def candidates(src,dst):
    # Independent point generation: signed coordinate-axis swaps plus shifts.
    out=[]
    for swap,s1,s2,tx,ty in product((False,True),(-1,1),(-1,1),
                                     range(-3,4),range(-3,4)):
        guesses=[]
        for x,y in src:
            u,v=(y,x) if swap else (x,y)
            guesses.append((s1*u+tx,s2*v+ty))
        if tuple(guesses)==tuple(dst):
            r=(0,s1,s2,0) if swap else (s1,0,0,s2)
            out.append((r,(tx,ty)))
    return out


def report():
    src=((0,0),(2,0),(0,1))
    dst=((3,1),(3,3),(2,1))
    good=PROPER[1],(3,1)
    mirror=IMPROPER[1],(3,1)
    require(two_points(src[:2],dst[:2])==("unique",good),"analytic")
    require(set(candidates(src[:2],dst[:2]))=={good,mirror},"two algebra classes")
    require(candidates(src,dst)==[good],"independent directional witness")
    pred=move(mirror,src[-1])
    require(pred==(4,1) and move(inv(mirror),pred)==src[-1],"mirror invertible")
    area = [det2(sub(v[1],v[0]),sub(v[2],v[0])) for v in (src,dst,dst[:2]+(pred,))]
    require(area==[2,2,-2],"orientation")
    require(two_points(src[:1],dst[:1])[0]=="underconstrained","one point")
    require(two_points((src[0],src[0]),dst[:2])[0]=="inconsistent","coincident")
    require(two_points(src[:2],((0,0),(3,0)))[0]=="inconsistent","scale")
    require(two_points(src[:2],((0,0),(F(6,5),F(8,5))))==
            ("unique",((F(3,5),F(-4,5),F(4,5),F(3,5)),(0,0))),"non-axis rational")
    test_point=(2,3)
    local=move(good,test_point)
    require(local==(0,3) and move(inv(good),local)==test_point,"inverse")
    raw_inverse=add(action(inv(good)[0],local),(-3,-1))
    require(raw_inverse==(0,-1),"wrong inverse shortcut")
    tb=(PROPER[1],(5,-1))
    late=move(tb,local)
    invalid_order=move(good,move(tb,test_point))
    require(late==(2,-1) and invalid_order==(2,3),"order contract")
    wrong=PROPER[1],(2,1)
    def world(time,way,model):
        base=(2*time,0) if way=="x" else (0,2*time)
        return add(base,move(model,test_point))
    differences=[sub(world(F(5,2),way,wrong),world(F(2),way,good))
                 for way in ("x","y")]
    require(differences==[(0,0),(-1,1)],"independent clock counterexample")
    count=0
    for r,tx,ty in product(PROPER,range(-2,3),range(-2,3)):
        model=r,(tx,ty)
        data=tuple(move(model,p) for p in src)
        require(two_points(src[:2],data[:2])==("unique",model),"analytic sweep")
        require(candidates(src,data)==[model],"signed permutation sweep")
        count+=1
    require(count==100,"sweep count")
    return {"candidate_counts":[2,1],"proper_heldout":dst[-1],"mirror_heldout":pred,
            "area":area,"inverse_shift":inv(good)[1],"wrong_inverse":raw_inverse,
            "world_events":[local,late],"invalid_order":invalid_order,
            "time_confound_difference":[[int(x) for x in d] for d in differences],"finite_sweep":count}


def main():
    parser=ArgumentParser()
    parser.add_argument("--report",required=True,action="store_true")
    parser.parse_args()
    print(json.dumps(report(),default=str,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
