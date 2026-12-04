import argparse
import itertools
import json
from fractions import Fraction as F

SCALES={"mm":F(1,1000),"m":F(1),"ms":F(1,1000),"s":F(1)}


def need(cond,label):
    if not cond:
        raise ValueError(label)


def quantity(number,unit,kind):
    needs={"length":("mm","m"),"time":("ms","s")}
    need(type(number) is int,"integer")
    need(unit in needs[kind],"incompatible unit")
    return number*SCALES[unit]


def compute(length, time):
    a=quantity(120,length,"length")
    b=quantity(180,length,"length")
    y=quantity(-40,length,"length")
    begin=quantity(200,time,"time")
    end=quantity(500,time,"time")
    dt=end-begin
    point=(3-y,2+b)
    p0=(3-y,2+a)
    d=b-a
    v=d/dt
    need(point[1]-p0[1]==v*dt and point[0]==p0[0],"internal closure")
    return (d,dt,v,point)


def contract(declared_length,declared_time,version):
    need(version=="paper-v1","fixture version")
    need(declared_length=="mm" and declared_time=="ms","source unit declaration")
    return compute(declared_length,declared_time)


def run():
    good=contract("mm","ms","paper-v1")
    expected=(F(3,50),F(3,10),F(1,5),(F(76,25),F(109,50)))
    need(good==expected,"anchor")
    rows={}
    for key,units in (
        ("correct",("mm","ms")),
        ("length_only",("m","ms")),
        ("time_only",("mm","s")),
        ("both",("m","s")),
    ):
        d,t,v,p=compute(*units)
        rows[key]=[str(x) for x in (d,t,v,*p)]
    need(rows["both"][2]==rows["correct"][2] and rows["both"]!=rows["correct"],
         "compensating fault")
    need(rows["length_only"][2]=="200" and rows["time_only"][2]=="1/5000","independent magnitudes")
    tests=0
    for dx,dt,le,te in itertools.product(range(-4,5),range(1,6),(1,1000),(1,1000)):
        d,t=F(dx,1000)*le,F(dt,1000)*te
        need(d/t==F(dx*le,dt*te),"ratio table")
        if dx:
            need((d/t==F(dx,dt))==(le==te),"nonzero cancellation")
        else:
            need(d/t==0,"weak zero")
        tests+=1
    errors=(
        (lambda: contract("m","s","paper-v1"),"source unit declaration"),
        (lambda: contract("mm","ms","paper-v2"),"fixture version"),
        (lambda: quantity(1,"s","length"),"incompatible unit"),
        (lambda: quantity(True,"m","length"),"integer"),
    )
    for apply,label in errors:
        try:
            apply()
        except ValueError as exc:
            need(str(exc)==label,"wrong rejection")
        else:
            raise ValueError("missing rejection")
    return {"cases":rows,"fields":["delta_m","dt_s","velocity_mps","map_x_m","map_y_m"],
            "grid":tests,"rejects":len(errors),"real_motion":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(json.dumps(run(),sort_keys=True,separators=(",",":")))
