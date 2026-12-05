"""Typed exact conversions on classroom pendulum snapshots; no input data sources."""
import argparse
from fractions import Fraction as Q
from pathlib import Path
import json

# kind, exact SI coefficient, power of pi
UNITS = {
 "kg":("mass",Q(1),0),"g":("mass",Q(1,1000),0),
 "m":("length",Q(1),0),"cm":("length",Q(1,100),0),"mm":("length",Q(1,1000),0),
 "s":("time",Q(1),0),"ms":("time",Q(1,1000),0),
 "m/s^2":("gravity",Q(1),0),"cm/s^2":("gravity",Q(1,100),0),
 "rad/s":("ang_speed",Q(1),0),"mrad/s":("ang_speed",Q(1,1000),0),"deg/s":("ang_speed",Q(1,180),1),
 "rad":("angle",Q(1),0),"deg":("angle",Q(1,180),1),"turn":("angle",Q(2),1),
 "kg*m^2":("inertia",Q(1),0),"kg*cm^2":("inertia",Q(1,10000),0),
 "g*mm^2":("inertia",Q(1,10**9),0),
 "N*m":("moment",Q(1),0),"N*cm":("moment",Q(1,100),0),
 "J":("energy",Q(1),0),"mJ":("energy",Q(1,1000),0),
}
ORDER=("mass","length","gravity","ang_speed","inertia")
BASE=(("2","kg"),("3","m"),("10","m/s^2"),("2","rad/s"),("18","kg*m^2"))
OTHER=(("2000","g"),("300","cm"),("1000","cm/s^2"),("2000","mrad/s"),("18000000000","g*mm^2"))

class UnitError(ValueError):
    pass

def cv(kind,value,unit):
    if unit not in UNITS:
        raise UnitError("unknown_unit")
    field,k,power=UNITS[unit]
    if field!=kind:
        raise UnitError("kind_mismatch")
    return Q(value)*k,power

def alter(items,j,value,unit):
    return items[:j]+((value,unit),)+items[j+1:]

def scalar_card(name,kind,value,unit):
    try:
        q,p=cv(kind,value,unit)
        return dict(id=name,kind=kind,status="converted",input=[value,unit],coefficient=str(q),pi_power=p)
    except UnitError as e:
        return dict(id=name,kind=kind,status=str(e),input=[value,unit],coefficient=None,pi_power=None)

def paper(name,src,frame="pivot_O"):
    clean=[]
    for k,(value,unit) in zip(ORDER,src):
        try:
            z,p=cv(k,value,unit)
        except UnitError as e:
            return dict(id=name,status=str(e),field=k,metrics=None)
        if p:
            return dict(id=name,status="symbolic_required",field=k,metrics=None)
        clean.append(z)
    if frame!="pivot_O":
        return dict(id=name,status="reference_mismatch",field="inertia",metrics=None)
    m,L,g,w,I=clean
    inert=m*L*L
    tip=L*w
    # Independent paper length and speed witness accompany all cards.
    residual=[I-inert,L-3,tip-6]
    return dict(id=name,status="qualified" if not any(residual) else "inconsistent",
                canonical=[str(z) for z in clean],reference=frame,metrics=dict(predicted_inertia=str(inert),
                predicted_speed=str(tip),gravity_moment=str(Q(3,5)*m*g*L),
                energy=str(inert*w*w/2+Q(1,5)*m*g*L),residual=[str(z) for z in residual]))

def build():
    return dict(schema="Z008-unit-contract-v1",model="paper ideal pendulum at sin=3/5 cos=4/5",
       snapshot=[
        paper("si",BASE),paper("multiscale",OTHER),
        paper("length_cm_mislabeled",alter(OTHER,1,"300","m")),
        paper("inertia_missed_square",alter(BASE,4,"1800","kg*cm^2")),
        paper("speed_mrad_mislabeled",alter(OTHER,3,"2000","rad/s")),
        paper("cancelled_inertia",( ("8","kg"),("3/2","m"),("10","m/s^2"),("4","rad/s"),("18","kg*m^2"))),
        paper("moment_as_mass",alter(BASE,0,"2","N*m")),
        paper("missing_unit",alter(BASE,1,"3","")),
        paper("degree_rate",alter(BASE,3,"180","deg/s")),
        paper("center_not_pivot",BASE,"mass_center"),
       ], conversions=[
        scalar_card("half_turn_degrees","angle","180","deg"),
        scalar_card("half_turn_revolution","angle","1/2","turn"),
        scalar_card("moment_cm","moment","6000","N*cm"),
        scalar_card("energy_milli","energy","48000","mJ"),
        scalar_card("energy_not_moment","moment","48","J"),
        scalar_card("interval_ms","time","20","ms"),
       ])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--new-dir",required=True,type=Path)
    d=ap.parse_args().new_dir; d.mkdir()
    (d/"report.json").write_text(json.dumps(build(),indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
