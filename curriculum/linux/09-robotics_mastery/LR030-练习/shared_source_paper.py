"""LR030 standalone synthetic capstone. No device, system, files, or network inputs."""
from argparse import ArgumentParser
from fractions import Fraction as F
from itertools import product
import json

PIX=(400,300)
WINDOW=(F(1199,2),F(1203,2))
HALF=F(1,2)


def require(ok,why):
    if not ok:
        raise ValueError(why)


def compare(**changes):
    x={"target_cam":"tag0","target_range":"tag0","event_cam":"E0",
       "event_range":"E0","range_window":WINDOW,"pixel_version":"K0",
       "range_role":"forward","ground":True,"signal":True,
       "mount":"paper-v1","forward":10,"witness":None,
       "witness_origin":"independent-W0","witness_window":(599,602)}
    x.update(changes)
    gate="admissible"
    if not x["signal"]:
        gate="signal"
    elif x["target_cam"]!=x["target_range"]:
        gate="target"
    elif x["event_cam"]!=x["event_range"]:
        gate="event"
    elif max(WINDOW[0],x["range_window"][0])>min(WINDOW[1],x["range_window"][1]):
        gate="disjoint_time"
    elif x["pixel_version"]!="K0" or x["mount"]!="paper-v1":
        gate="version"
    elif x["range_role"]!="forward":
        gate="quantity"
    elif not x["ground"]:
        gate="ground_unproven"
    if gate!="admissible":
        return {"gate":gate,"internal":None,"absolute":"not_evaluated"}
    optical_y=F(PIX[1]-240,400)
    derived=F(3,2)/optical_y
    values=derived+3,F(x["forward"])+3
    gap=abs(values[0]-values[1])
    if gap>HALF:
        result="internal_conflict"
    elif (x["witness"] is None or x["witness_origin"]!="independent-W0" or
          not (x["witness_window"][0]<=WINDOW[0]<=WINDOW[1]<=x["witness_window"][1])):
        result="absolute_unproven"
    elif max(abs(v-x["witness"]) for v in values)<=HALF:
        result="absolute_pass_for_x"
    else:
        result="absolute_conflict"
    return {"gate":gate,"internal":gap,"values":values,"absolute":result}


def generate(physical,truth):
    """A separate construction from true coordinates to observable local values."""
    z=truth-physical
    if z<=0:
        return None
    u=F(320)+F(400*2,z)
    v=F(240)+F(600,z)
    return u,v,z


def worlds():
    result=[]
    ran=0
    for origin,target in product(range(5),range(5,17)):
        if generate(origin,target)==(*PIX,10):
            result.append((origin,target))
        ran+=1
    require(ran==60 and result==[(origin,origin+10) for origin in range(5)],
            "forward synthesized witnesses")
    return result,ran


def variance(values):
    m=sum(values)/len(values)
    return sum((x-m)**2 for x in values)/len(values)


def error_model():
    ensemble=[(F(c+u),F(c+v)) for c,u,v in product((-2,2),(-1,1),(-1,1))]
    va=variance([x for x,y in ensemble])
    vb=variance([y for x,y in ensemble])
    cov=sum(x*y for x,y in ensemble)/len(ensemble)
    delta=variance([x-y for x,y in ensemble])
    mean=variance([(x+y)/2 for x,y in ensemble])
    require((va,vb,cov,delta,mean)==(5,5,4,2,F(9,2)),"two routes to variation")
    require(mean==(va+vb+2*cov)/4 and delta==va+vb-2*cov,"covariance criterion")
    return {"individual":va,"covariance":cov,"difference_variance":delta,
            "average_variance":mean,"wrong_independent_variance":(va+vb)/4}


def report():
    fixtures={
        "witness_agrees":{"witness":13},
        "witness_conflicts":{"witness":10},
        "witness_missing":{},
        "witness_shared":{"witness":13,"witness_origin":"P0-derived"},
        "witness_window_partial":{"witness":13,"witness_window":(601,605)},
        "inclusive_bound":{"witness":F(25,2)},
        "identity_mismatch":{"target_range":"tag1"},
        "event_mismatch":{"event_range":"E1"},
        "time_disjoint":{"range_window":(602,605)},
        "version_mismatch":{"pixel_version":"K1"},
        "wrong_mount":{"mount":"paper-v2"},
        "wrong_quantity":{"range_role":"radial"},
        "missing_ground":{"ground":False},
        "low_signal":{"signal":False},
        "internal_conflicts":{"forward":12,"witness":13},
    }
    checked={k:compare(**v) for k,v in fixtures.items()}
    want=["absolute_pass_for_x","absolute_conflict","absolute_unproven",
          "absolute_unproven","absolute_unproven","absolute_pass_for_x",
          "target","event","disjoint_time","version","version","quantity",
          "ground_unproven","signal","internal_conflict"]
    out=[row["absolute"] if row["gate"]=="admissible" else row["gate"]
         for row in checked.values()]
    require(out==want,"cases")
    require(all(checked[k]["internal"]==0 for k in list(checked)[:6]),"same agreement")
    joint,tested=worlds()
    require((0,10) in joint and (3,13) in joint,"identical observations")
    narrowed={str(w):[p for p in joint if p[1]==w] for w in (10,13)}
    require(narrowed=={"10":[(0,10)],"13":[(3,13)]},"absolute reference restricts world")
    require(F(29-33,32)==F(-1,8),"optional zero witness")
    return {"stages":checked,"candidate_worlds":joint,"forward_tested":tested,
            "condition_on_reference":narrowed,"shared_error":error_model()}


def main():
    p=ArgumentParser()
    p.add_argument("--report",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(report(),default=str,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
