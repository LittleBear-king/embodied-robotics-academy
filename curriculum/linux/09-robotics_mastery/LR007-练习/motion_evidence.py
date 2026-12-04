import argparse
import itertools
import json
from fractions import Fraction as Q

FROZEN=("paper-map","paper-clock","era-a")


def require(condition,label):
    if not condition:
        raise ValueError(label)


def measure(records):
    require(len(records)>=2,"not enough observations")
    require(all(key==FROZEN and role=="position" for key,role,_,_ in records),
            "invalid observation identity")
    distance, integral, segment=Q(0),Q(0),[]
    for (_,_,l,x),(_,_,r,y) in zip(records,records[1:]):
        require(r>l,"time order")
        dt=Q(r-l,1000)
        dx=Q(y-x,1000)
        v=dx/dt
        segment.append(v)
        distance+=abs(dx)
        integral+=v*dt
    elapsed=Q(records[-1][2]-records[0][2],1000)
    displacement=Q(records[-1][3]-records[0][3],1000)
    require(displacement==integral,"integration closure")
    return displacement,distance,displacement/elapsed,distance/elapsed,segment


def lift(positions,times):
    return tuple((FROZEN,"position",t,x) for x,t in zip(positions,times))


def report():
    base=lift((0,2,5,1),(0,20,50,70))
    detour=lift((0,3,2,5,1),(0,10,20,50,70))
    delta,path,mean,speed,segments=measure(base)
    d2,p2,*_=measure(detour)
    require((delta,path,mean,speed)==(Q(1,1000),Q(9,1000),Q(1,70),Q(9,70)),
            "independent paper values")
    require(segments==[Q(1,10),Q(1,10),Q(-1,5)],"segment slopes")
    require((d2,p2)==(delta,Q(11,1000)) and detour[:1]+detour[2:]==base,
            "same samples different travel")
    predicted=Q(1,10)*Q(70,1000)
    require(predicted-delta==Q(6,1000),"command is distinct")
    checks=0
    for a,b,c,d in itertools.product(range(-2,3),repeat=4):
        x,y,*_=measure(lift((a,b,c,d),(0,20,50,70)))
        independent=Q(max(b-a,0)+max(c-b,0)+max(d-c,0)+max(a-b,0)+max(b-c,0)+max(c-d,0),1000)
        require(y==independent and y>=abs(x),"grid path")
        checks+=1
    rejects=(
        (base[:1]+((FROZEN,"position",0,8),),"time order"),
        (base[:1]+((("paper-map","paper-clock","era-b"),"position",20,2),),"invalid observation identity"),
        (base[:1]+((FROZEN,"command",20,2),),"invalid observation identity"),
    )
    for bad,label in rejects:
        try:
            measure(bad)
        except ValueError as exc:
            require(str(exc)==label,"wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"displacement_m":str(delta),"polyline_m":str(path),"detour_m":str(p2),
            "mean_velocity_mps":str(mean),"polyline_speed_mps":str(speed),
            "segment_mps":[str(v) for v in segments],"command_model_m":str(predicted),
            "grid":checks,"rejects":len(rejects),"real_motion":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(report(),sort_keys=True,separators=(",",":")))
