import argparse
import itertools
import json
from fractions import Fraction as Q

ERA=("paper-clock","run-a")
EPOCH=1_700_000_000
SCALE={"ns":1,"us":1000,"ms":1000000,"s":1000000000}


def require(condition,label):
    if not condition:
        raise ValueError(label)


def ns(value,unit):
    require(type(value) is int,"integer tick")
    require(unit in SCALE,"unsupported unit")
    return value*SCALE[unit]


def split(sec,nsec):
    require(type(sec) is int and type(nsec) is int and 0<=nsec<10**9,
            "invalid split stamp")
    return ns(sec,"s")+nsec


def pose_at(query,first,last):
    clock,semantic,t=query
    left_clock,l,x=first
    right_clock,r,y=last
    require(clock==left_clock==right_clock,"clock or era mismatch")
    require(semantic=="event","not event time")
    require(l<=t<=r and l<r,"outside interval")
    return x+(y-x)*Q(t-l,r-l)


def report():
    t0=split(EPOCH,0); t1=split(EPOCH,50_000_000)
    event=ns(EPOCH*10**6+25_000,"us")
    observed=ns(EPOCH*1000+40,"ms")
    first,last=(ERA,t0,1),(ERA,t1,3)
    sensor,extrinsic=Q(5,2),Q(1,2)
    body=sensor+extrinsic
    pose=pose_at((ERA,"event",event),first,last)
    world=pose+body
    wrong=pose_at((ERA,"event",observed),first,last)+body
    require((body,pose,world,wrong)==(3,2,5,Q(28,5)),"geometric anchor")
    require(world-pose-extrinsic==sensor,"inverse check")
    require(event-t0==25_000_000 and observed-event==15_000_000,"time anchor")
    require(float(Q(t0,10**9))==float(Q(t0+1,10**9)),"float precision witness")
    require(split(-1,900_000_000)==-100_000_000,"negative stamp")
    grid=0
    for sec, tick in itertools.product(range(-6,7),range(0,1000,25)):
        r=split(sec,tick*10**6)
        require(r==ns(sec*1000+tick,"ms")==ns(sec*10**6+tick*1000,"us"),"grid")
        grid+=1
    negatives=(
        (lambda: pose_at((ERA,"received",observed),first,last),"not event time"),
        (lambda: pose_at((("paper-clock","run-b"),"event",event),first,last),"clock or era mismatch"),
        (lambda: pose_at((("other-clock","run-a"),"event",event),first,last),"clock or era mismatch"),
        (lambda: pose_at((ERA,"event",ns(EPOCH*10**6+25_000,"ns")),first,last),"outside interval"),
        (lambda: split(EPOCH,10**9),"invalid split stamp"),
        (lambda: ns(True,"s"),"integer tick"),
        (lambda: ns(1,"auto"),"unsupported unit"),
    )
    for fn,label in negatives:
        try:
            fn()
        except ValueError as exc:
            require(str(exc)==label,"wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"relative_ns":event-t0,"arrival_delay_ns":observed-event,
            "body_m":str(body),"map_m":str(world),"wrong_arrival_m":str(wrong),
            "error_m":str(wrong-world),"float_adjacent_collapsed":True,
            "grid":grid,"rejects":len(negatives),"real_data":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
