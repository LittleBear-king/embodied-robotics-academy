"""Independent hand values, expanded dimensional scales and scalar invariants."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

def require(flag,message):
    if not flag:
        raise ValueError(message)

def metric(values):
    i,v,t,e,r0,r1,r2=values.split()
    return dict(predicted_inertia=i,predicted_speed=v,gravity_moment=t,energy=e,residual=[r0,r1,r2])

def complete(n,canonical,values,status):
    c=canonical.split()
    m,L,g,w,I=map(Q,c)
    d=metric(values)
    # Reexpress the world geometry directly: height is L minus projected drop;
    # use translational kinetic energy from linear speed, not the angular formula.
    x=Q(3,5)*L
    height=L-Q(4,5)*L
    ear=(m*(L*w)**2/2 + (m*g)*height)
    require(ear==Q(d["energy"]),n)
    require((m*g)*x==Q(d["gravity_moment"]),n)
    pv=Q(d["predicted_speed"]); pi=Q(d["predicted_inertia"])
    require((I-pi,L-3,pv-6)==tuple(map(Q,d["residual"])),n)
    return dict(id=n,canonical=c,metrics=d,reference="pivot_O",status=status)

def empty(n,status,f):
    return dict(id=n,status=status,field=f,metrics=None)

def conv(n,k,val,unit,coef,pi,status="converted"):
    return dict(id=n,kind=k,input=[val,unit],coefficient=coef,pi_power=pi,status=status)

def build():
    require(2000*Q(1,1000)==2 and 300*Q(1,100)==3 and 1000*Q(1,100)==10,"length/mass witness")
    require(18000000000*Q(1,1000)*Q(1,1000)**2==18,"inertia witness")
    require(1800*Q(1,100)**2==Q(9,50),"square witness")
    require(2000*Q(1,1000)==2,"angular scale witness")
    return dict(schema="Z008-unit-contract-v1",model="paper ideal pendulum at sin=3/5 cos=4/5",
      snapshot=[
       complete("si","2 3 10 2 18","18 6 36 48 0 0 0","qualified"),
       complete("multiscale","2 3 10 2 18","18 6 36 48 0 0 0","qualified"),
       complete("length_cm_mislabeled","2 300 10 2 18","180000 600 3600 361200 -179982 297 594","inconsistent"),
       complete("inertia_missed_square","2 3 10 2 9/50","18 6 36 48 -891/50 0 0","inconsistent"),
       complete("speed_mrad_mislabeled","2 3 10 2000 18","18 6000 36 36000012 0 0 5994","inconsistent"),
       complete("cancelled_inertia","8 3/2 10 4 18","18 6 72 168 0 -3/2 0","inconsistent"),
       empty("moment_as_mass","kind_mismatch","mass"),
       empty("missing_unit","unknown_unit","length"),
       empty("degree_rate","symbolic_required","ang_speed"),
       empty("center_not_pivot","reference_mismatch","inertia"),
      ],conversions=[
       conv("half_turn_degrees","angle","180","deg","1",1),
       conv("half_turn_revolution","angle","1/2","turn","1",1),
       conv("moment_cm","moment","6000","N*cm","60",0),
       conv("energy_milli","energy","48000","mJ","48",0),
       conv("energy_not_moment","moment","48","J",None,None,"kind_mismatch"),
       conv("interval_ms","time","20","ms","1/50",0),
      ])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    wanted=(json.dumps(build(),indent=2,sort_keys=True)+"\n").encode("utf-8")
    require(p.parse_args().report.read_bytes()==wanted,"independent paper units oracle mismatch")
    print("Z008: ten snapshots and six scalar conversions match hand values")

if __name__=="__main__":
    main()
