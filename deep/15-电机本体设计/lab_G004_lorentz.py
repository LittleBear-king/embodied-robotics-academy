#!/usr/bin/env python3
"""Toy conductor and magnetic torque cases. No hardware or solver."""
from math import sin,cos,pi,isclose,sqrt

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def scale(k,a): return tuple(k*x for x in a)
def cross(a,b):
    x,y,z=a;u,v,w=b
    return (y*w-z*v,z*u-x*w,x*v-y*u)
def dot(a,b): return sum(x*y for x,y in zip(a,b))

def loop(phi, width=.04, height=.10, center=(0.,0.,0.)):
    u=(cos(phi),sin(phi),0.)
    v=(0.,0.,1.)
    return [add(center,add(scale(p*width/2,u),scale(q*height/2,v)))
            for p,q in ((-1,-1),(1,-1),(1,1),(-1,1))]

def wrench(vertices,current,field,about=(0,0,0)):
    f=t=(0.,0.,0.)
    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
        mid=scale(.5,add(a,b))
        seg_f=scale(current,cross(sub(b,a),field(mid)))
        f=add(f,seg_f)
        t=add(t,cross(sub(mid,about),seg_f))
    return f,t

def close(a,b,tol=1e-12):
    assert all(isclose(x,y,rel_tol=0,abs_tol=tol) for x,y in zip(a,b)),(a,b)

def main():
    # Constant field: middle-point force and moment are exact for straight wires.
    b=lambda _: (0,.50,0)
    for phi in (0.,pi/6,pi/2,pi):
        f,t=wrench(loop(phi),2.,b)
        close(f,(0,0,0))
        close(t,(0,0,2.*.04*.10*.50*sin(phi)))
        fn,tn=wrench(loop(phi),-2.,b)
        close(fn,scale(-1,f));close(tn,scale(-1,t))
        _,other=wrench(loop(phi),2.,b,about=(.07,-.2,.3))
        close(other,t)
    print("PASS uniform-field force couple, dipole formula, zero pose and sign reversal")
    b2=lambda xyz: (0.,.5+3.*xyz[0],0.)
    # phi=0: axial-edge loads are uniform at fixed x; the width-edge loads cancel
    # in the net force and moment for this symmetric setup (not zero per edge).
    f,t=wrench(loop(0.),2,b2)
    assert sqrt(dot(f,f))>0.01
    d=(.03,.04,.05)
    f2,t2=wrench(loop(0.),2,b2,about=d)
    close(f2,f);close(t2,sub(t,cross(d,f)))
    print("PASS nonuniform-field net force changes the moment reference rule",f)
    # A lossless scalar coupling point plus an explicit resistive term.
    # K is a hypothetical instantaneous gear-free motor coupling, not a rating.
    k=.08;r=.30
    for i,w in ((2,30),(-2,30),(2,-30),(2,0)):
        tau=k*i;e=k*w;v=r*i+e
        assert isclose(v*i,tau*w+r*i*i,abs_tol=1e-12)
        assert abs(tau)>0
        if not w: assert tau*w==0 and r*i*i>0
    print("PASS signed power; braking and holding distinguished from zero output torque")

if __name__=="__main__":
    main()
