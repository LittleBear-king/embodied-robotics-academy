#!/usr/bin/env python3
"""Quadrature and complex-plane teaching fixtures. No real input/output."""
from cmath import phase
from math import atan2,cos,sin,pi,hypot,isclose,isfinite

def recover(x,y,min_radius=1e-6):
    if not (isfinite(x) and isfinite(y) and min_radius>0):
        return None
    r=hypot(x,y)
    return (r,atan2(y,x)) if r>=min_radius else None

def angle_error(y,x):
    return atan2(sin(y-x),cos(y-x))

def normalize(x,y,offset,scale):
    if not all(isfinite(v) for v in (*offset,*scale)) or min(scale)<=0:
        raise ValueError("invalid normalization")
    return ((x-offset[0])/scale[0],(y-offset[1])/scale[1])

def main():
    for deg in (35,135,215,315,-20):
        th=deg*pi/180
        rx=recover(3*cos(th),3*sin(th))
        assert rx is not None and isclose(rx[0],3)
        assert isclose(angle_error(rx[1],th),0,abs_tol=1e-12)
    assert recover(0,0) is None and recover(1e-8,0) is None and recover(float("nan"),1) is None
    assert isclose(atan2(3,0),pi/2) and isclose(atan2(-3,0),-pi/2)
    print("PASS all quadrants and refuse weak/invalid/zero evidence")

    z=complex(3,4)
    r=complex(0,1)
    assert r*z==complex(-4,3) and abs(r*z)==abs(z)==5
    assert r.conjugate()*(r*z)==z
    assert z.conjugate()*z==25
    assert isclose(angle_error(phase(z.conjugate()),-phase(z)),0,abs_tol=1e-12)
    print("PASS complex rotation, conjugation and inverse")
    
    th=pi/3
    x,y=2+4*cos(th),-1+2*sin(th)
    corrected=recover(*normalize(x,y,(2,-1),(4,2)))
    assert corrected and isclose(corrected[0],1) and isclose(corrected[1],th)
    raw=recover(x,y)
    assert raw and abs(angle_error(raw[1],th))>pi/8
    x_wrong=2+4*cos(th+.07)
    wrong=recover(*normalize(x_wrong,y,(2,-1),(4,2)))
    assert wrong and abs(angle_error(wrong[1],th))>.01
    assert recover(*normalize(2,-1,(2,-1),(4,2))) is None
    print("PASS affine offset/gain correction and asynchronous sampling counterexample")
if __name__=="__main__": main()
