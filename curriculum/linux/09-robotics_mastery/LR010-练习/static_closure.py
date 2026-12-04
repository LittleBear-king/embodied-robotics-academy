import argparse
import itertools
import json
from fractions import Fraction as Q

BODY=("body","paper-a",1)
MAP=("map","paper-a",1)
SENSOR=("sensor","paper-a",1)
TICK=("paper-clock","run-1",250_000_000)
SB=(SENSOR,BODY,-1,(1,3))
BM=(BODY,MAP,1,(4,-2))


def require(condition,name):
    if not condition:
        raise ValueError(name)


def tick(domain,era,value,unit):
    require(type(value) is int and unit in ("ms","us","ns"),"time scale")
    return domain,era,value*{"ms":10**6,"us":10**3,"ns":1}[unit]


def mm(point,unit):
    require(unit=="mm","source length")
    return tuple(Q(v,1000) for v in point)


def turn(q,v):
    x,y=v
    return ((x,y),(-y,x),(-x,-y),(y,-x))[q%4]


def inverse(edge):
    a,b,k,t=edge
    return b,a,-k,turn(-k,tuple(-x for x in t))


def apply(item,edge):
    frame,stamp,kind,v=item
    src,dst,k,t=edge
    require(frame==src,"frame")
    require(stamp==TICK,"clock or event")
    require(kind in ("point","direction"),"kind")
    r=turn(k,v)
    return dst,stamp,kind,tuple(x+y for x,y in zip(r,t)) if kind=="point" else r


def project(item,sb=SB,bm=BM):
    return apply(apply(item,sb),bm)


def encode(pair):
    return [str(Q(v)) for v in pair]


def run():
    stamp=tick("paper-clock","run-1",250,"ms")
    require(stamp==tick("paper-clock","run-1",250_000,"us")==TICK,"time witness")
    p=(SENSOR,stamp,"point",mm((2000,-1000),"mm"))
    q=(SENSOR,stamp,"point",mm((-1000,2000),"mm"))
    v=(SENSOR,stamp,"direction",mm((2000,-1000),"mm"))
    body=apply(p,SB)
    mp,mq,mv=map(project,(p,q,v))
    require((body[3],mp[3],mq[3],mv[3])==((0,1),(3,-2),(0,1),(2,-1)),
            "independent geometry")
    require(apply(apply(mp,inverse(BM)),inverse(SB))==p,"closure")
    bad_edge=(SENSOR,BODY,1,(1,3))
    wrong=project(p,bad_edge)
    require(wrong[3]==(-1,0) and wrong!=mp,"sign witness")
    require(apply(apply(wrong,inverse(BM)),inverse(bad_edge))==p,"bad still closes")
    grid=0
    for x,y,kind in itertools.product(range(-3,4),range(-3,4),("point","direction")):
        item=SENSOR,stamp,kind,(x,y)
        got=project(item)
        expected=(x+1,y-1) if kind=="point" else (x,y)
        require(got[3]==expected,"independent closed form")
        require(apply(apply(got,inverse(BM)),inverse(SB))==item,"grid reverse")
        grid+=1
    errors=(
        (lambda: mm((2000,-1000),"m"),"source length"),
        (lambda: project((("sensor","paper-a",2),stamp,"point",p[3])),"frame"),
        (lambda: project((SENSOR,tick("paper-clock","run-2",250,"ms"),"point",p[3])),"clock or event"),
        (lambda: project((SENSOR,tick("paper-clock","run-1",250,"us"),"point",p[3])),"clock or event"),
        (lambda: project((SENSOR,stamp,"velocity",p[3])),"kind"),
        (lambda: apply(p,BM),"frame"),
    )
    for fn,expect in errors:
        try:
            fn()
        except ValueError as ex:
            require(str(ex)==expect,"wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"body_m":encode(body[3]),"map_m":encode(mp[3]),"second_m":encode(mq[3]),
            "direction_m":encode(mv[3]),"wrong_map_m":encode(wrong[3]),"wrong_closes":True,
            "event_ns":stamp[2],"grid":grid,"rejects":len(errors),"real_motion":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
