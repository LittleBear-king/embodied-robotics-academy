#!/usr/bin/env python3
"""2804 module worksheet, entirely synthetic except the candidate tooth counts."""
from math import isclose, pi

def motor_point(t_out, omega_out, ratio, eff):
    if ratio <= 0 or not 0 < eff <= 1:
        raise ValueError("positive ratio and 0 < forward efficiency <= 1 required")
    return t_out/(ratio*eff), ratio*omega_out

def planetary_ratio(sun, ring, pinion):
    if min(sun,ring,pinion) <= 0 or ring != sun+2*pinion:
        raise ValueError("nominal equal-module center-distance relation fails")
    return 1+ring/sun

def trace():
    ratio=planetary_ratio(20,60,20)
    assert ratio==4 and (20+60)%4==0
    torque=0.5*9.81*0.08
    w=120*pi/180
    t,w_in=motor_point(torque,w,ratio,0.75)
    assert isclose(t,0.1308) and isclose(w_in/(2*pi)*60,80)
    assert isclose(t*w_in,torque*w/0.75)
    print(f"PASS output {torque:.4f} N m, {w:.4f} rad/s, {torque*w:.4f} W")
    print(f"PASS motor {t:.4f} N m, {w_in/(2*pi)*60:.1f} RPM, {t*w_in:.4f} W")
    # Motor single turn at 40 degrees; unknown unwrapped branch.
    branches=[(40+k*360)/ratio for k in range(4)]
    assert branches==[10,100,190,280]
    print("PASS ambiguous output positions (degrees):",branches)
    try:
        planetary_ratio(20,60,19)
    except ValueError:
        print("PASS rejects incompatible center distance")
    else:
        raise AssertionError("unexpected acceptance")
    try:
        motor_point(torque,w,ratio,1.01)
    except ValueError:
        print("PASS rejects unphysical efficiency")
    else:
        raise AssertionError("unexpected acceptance")
    assert isclose(0.1/(9/1000),100/9)
    print("PASS bearing reaction scale (pure moment): 11.11 N; not a life rating")

if __name__=="__main__":
    trace()
