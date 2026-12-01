"""J083 review of invented windows only, never a subsystem controller."""
import csv
import io
import math
from pathlib import Path


def replay(text):
    per={}
    for row in csv.DictReader(io.StringIO(text)):
        case,kind=row["case"],row["kind"]
        if kind not in ("baseline","transition","motoring_pos","motoring_neg","regen"):
            raise ValueError("unrecognized window")
        vals=[float(row[k]) for k in ("t0_s","t1_s","bus_w","torque_nm","speed_rads","temp0_c","temp1_c")]
        if not all(map(math.isfinite,vals)):
            raise ValueError("nonfinite sample")
        per.setdefault(case,[]).append((kind,*vals))
    if not per:
        raise ValueError("no windows")
    return {name:summarize(windows) for name,windows in per.items()}


def summarize(windows):
    category=windows[0][0]
    previous=None
    bus=mech=duration=0
    max_slope=0
    modes={"motoring_pos":1,"motoring_neg":-1}
    for kind,t0,t1,pin,torque,v,t_a,t_b in windows:
        if kind!=category or t1<=t0 or (previous is not None and (t0,t_a)!=previous):
            raise ValueError("window is discontinuous or mixed")
        pout=torque*v
        if category in modes and not (pin>0 and modes[category]*v>0 and 0<pout<=pin):
            raise ValueError("wrong quadrant or unsupported power balance")
        if category=="regen" and not (pout<pin<0):
            raise ValueError("invalid power accounting")
        if category=="baseline" and not (pin>=0 and pout==0):
            raise ValueError("not the paper no-work baseline")
        dt=t1-t0
        max_slope=max(max_slope,abs(t_b-t_a)/dt)
        duration+=dt
        bus+=pin*dt
        mech+=pout*dt
        previous=(t1,t_b)

    eta=None
    if category in modes:
        eta=mech/bus
    if category=="regen":
        eta=bus/mech
    thermal="paper_not_steady"
    if category!="transition" and len(windows)>=2 and duration>=4 and max_slope<=.051:
        thermal="paper_sampled_plateau"
    return {"category":category,"input_j":bus,"mechanical_j":mech,"ratio":eta,
            "thermal_label":thermal,"operation_approval":False}


if __name__=="__main__":
    print(replay(Path(__file__).with_name("windows.csv").read_text(encoding="utf-8")))
