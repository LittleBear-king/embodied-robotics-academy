import argparse
import itertools
import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Vector:
    frame: str
    epoch: str
    event: str
    subject: str
    unit: str
    xy: tuple


def require(condition,label):
    if not condition:
        raise ValueError(label)


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b))


def difference(a,b):
    return tuple(x-y for x,y in zip(a,b))


def turn(k,xy):
    x,y=xy
    return ((x,y),(-y,x),(-x,-y),(y,-x))[k%4]


def as_frame(v,edge):
    source,target,quarter=edge
    require(v.frame==source,"wrong source frame")
    return Vector(target,v.epoch,v.event,v.subject,v.unit,turn(quarter,v.xy))


def total(a,b):
    for field in ("frame","epoch","event","subject","unit"):
        require(getattr(a,field)==getattr(b,field),f"different {field}")
    return Vector(a.frame,a.epoch,a.event,a.subject,a.unit,plus(a.xy,b.xy))


def paper():
    sensor=Vector("sensor","era-a","tick-3","paper-body-origin","m/s",(2,3))
    body=Vector("body","era-a","tick-3","paper-body-origin","m/s",(1,-1))
    sb=("sensor","body",-1)
    bm=("body","map",1)
    s_in_b=as_frame(sensor,sb)
    b_in_m=as_frame(body,bm)
    correct=as_frame(total(s_in_b,body),bm)
    independent=total(as_frame(as_frame(sensor,sb),bm),b_in_m)
    require(s_in_b.xy==(3,-2) and b_in_m.xy==(1,1),"basis anchors")
    require(correct==independent and correct.xy==(3,4),"closure")
    mislabeled=Vector("body",sensor.epoch,sensor.event,sensor.subject,sensor.unit,sensor.xy)
    wrong=as_frame(total(mislabeled,body),bm).xy
    require(wrong==(-2,3),"wrong attribution")
    p_body=plus(turn(-1,(2,3)),(1,2))
    p_map=plus(turn(1,p_body),(4,-1))
    require(p_map==(4,3) and turn(1,turn(-1,(2,3)))==(2,3),"point not vector")
    shifted=plus(body.xy,(-4,2))
    require(shifted==(-3,1) and turn(1,shifted)==(-1,-3),"reference point")
    local1,local2=(1,0),(1,0)
    world1,world2=plus((0,0),local1),plus((1,0),local2)
    moving_case=(difference(local2,local1),difference(world2,world1))
    require(moving_case==((0,0),(1,0)),"moving origin witness")
    tested=0
    axes=((1,0),(0,1),(-1,0),(0,-1))
    for k,x,y in itertools.product(range(4),range(-4,5),range(-4,5)):
        predicted=(x*axes[k][0]+y*axes[(k+1)%4][0],
                   x*axes[k][1]+y*axes[(k+1)%4][1])
        require(turn(k,(x,y))==predicted and turn(-k,predicted)==(x,y),"basis grid")
        tested+=1
    negatives=(
        (lambda: as_frame(body,sb),"wrong source frame"),
        (lambda: total(sensor,body),"different frame"),
        (lambda: total(body,Vector("body","era-b",body.event,body.subject,body.unit,(0,0))),"different epoch"),
        (lambda: total(body,Vector("body",body.epoch,"tick-4",body.subject,body.unit,(0,0))),"different event"),
        (lambda: total(body,Vector("body",body.epoch,body.event,"paper-other-point",body.unit,(0,0))),"different subject"),
        (lambda: total(body,Vector("body",body.epoch,body.event,body.subject,"m",(0,0))),"different unit"),
    )
    for fn,expected in negatives:
        try:
            fn()
        except ValueError as exc:
            require(str(exc)==expected,"wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"sensor_in_body":s_in_b.xy,"map_sum_mps":correct.xy,"wrong_map_sum_mps":wrong,
            "equal_digits_point_map_m":p_map,"shifted_velocity_map_mps":turn(1,shifted),
            "moving_case_m":moving_case,"grid":tested,"rejects":len(negatives),"real_motion":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(paper(),sort_keys=True,separators=(",",":")))
