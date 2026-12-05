"""Z022 fixed paper-only gear power cards; no external inputs or libraries."""
import argparse
import json
from fractions import Fraction as F
from pathlib import Path


def evaluate(g,s,w,t,eta,flow="forward",paired=True,steady=True):
    payload=dict(motor_speed=None,motor_torque=None,p_input=None,p_output=None,loss=None)
    if g<=0 or s not in [-1,1] or not (0<eta<=1):
        return dict(status="invalid_contract",limits=[],**payload)
    if not paired:
        return dict(status="unpaired_ports",limits=[],**payload)
    if not steady:
        return dict(status="unknown_storage",limits=[],**payload)
    power=t*w
    if not power:
        return dict(status="zero_power_efficiency_undefined",limits=[],**payload)
    if not ((power>0 and flow=="forward") or (power<0 and flow=="reverse")):
        return dict(status="unqualified_flow",limits=[],**payload)
    m_w=s*g*w
    if flow=="forward":
        p_in=power/eta
        p_out=power
        max_motor_p=36
        max_load_p=24
    else:
        p_in=-power
        p_out=eta*p_in
        max_motor_p=14
        max_load_p=26
    m_t=(p_in if flow=="forward" else -p_out)/m_w
    flags=[
       ("gear_speed",abs(m_w)>10),("motor_speed",abs(m_w)>12),
       ("motor_torque",abs(m_t)>4),("gear_load_torque",abs(t)>16),
       ("motor_power",(p_in if flow=="forward" else p_out)>max_motor_p),
       ("gear_load_power",abs(power)>max_load_p)]
    limits=[name for name,over in flags if over]
    return dict(status="limited" if limits else "within",limits=limits,motor_speed=str(m_w),
                motor_torque=str(m_t),p_input=str(p_in),p_output=str(p_out),loss=str(p_in-p_out))


def run():
    f=F(3,4); r=F(1,2)
    cards=dict(G3=(3,1,2,12,f),G4=(4,1,2,12,f),G5=(5,1,2,12,f),G6=(6,1,2,12,f),
               impossible_power=(5,1,2,15,f),mirrored=(4,-1,2,12,f),negative_motion=(4,1,-2,-12,f),
               recoverable_paper=(4,1,2,-12,r,"reverse"),reverse_power=(4,1,2,-15,r,"reverse"),
               stopped=(4,1,0,12,f),unpaired=(4,1,2,12,f,"forward",False),
               unknown_storage=(4,1,2,12,f,"forward",True,False),
               wrong_flow=(4,1,2,-12,f),wrong_eta=(4,1,2,12,F(5,4)))
    return dict(rows={name:evaluate(*card) for name,card in cards.items()},
                interval=dict(g_min="4",g_max="5",integer_candidates=[4,5]))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path,required=True)
    d=p.parse_args().new_dir
    d.mkdir()
    (d/"report.json").write_text(json.dumps(run(),sort_keys=True,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
