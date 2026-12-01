"""Synthetic scalar thermal RC cycles with matched mean power; standard library only."""
from math import expm1

R,C=2.0,3.0  # dimensionless thermal analog

def closed(on,off,hi,lo):
    dh=-expm1(-on/(R*C)); dl=-expm1(-off/(R*C))
    # cold and hot extrema of the unique stationary time-periodic orbit.
    a,b=1-dh,1-dl
    den=-expm1(-(on+off)/(R*C))
    y0=(b*dh*R*hi+dl*R*lo)/den
    ymax=a*y0+dh*R*hi
    return y0,ymax

def advancement(y,dt,p):
    return y+dt*(p-y/R)/C

def numeric(on,off,hi,lo,h):
    y=0.
    count=(round(on/h), round(off/h))
    assert abs(count[0]*h-on)<1e-12 and abs(count[1]*h-off)<1e-12
    for _ in range(250):
        start=y
        accum=0.
        for phase,(p,n) in enumerate(zip((hi,lo),count)):
            for j in range(n):
                accum+=y*h
                z=advancement(y,h,p)
                assert abs(C*(z-y)-h*(p-y/R))<1e-12
                y=z
            if phase==0:
                peak=y
    return start,peak,accum/(on+off)

def close(a,b,e=1e-10):
    assert abs(a-b)<e,(a,b)

def main():
    cases=[(2.,2.,2.,0.),(8.,8.,2.,0.),(1.,3.,4.,0.)]
    ps=[]
    for args in cases:
        on,off,hi,lo=args
        cold,peak=closed(*args)
        mean=(on*hi+off*lo)/(on+off)
        close(mean,1.)
        errors=[]
        for h in (.125,.0625,.03125):
            s,b,m=numeric(*args,h)
            close(m,R*mean)
            errors.append(max(abs(s-cold),abs(b-peak)))
        assert 1.9<errors[0]/errors[1]<2.1 and 1.9<errors[1]/errors[2]<2.1
        assert cold<R*mean<peak
        ps.append(peak)
        print(args, 'cold/peak:',round(cold,6),round(peak,6), 'mean:',R*mean)
    assert ps[1]>ps[0] and ps[2]>ps[0]
    for value in closed(1,3,1,1):
        close(value,R)
    print('PASS: closed cycle vs independent Euler, same mean/different peak, conservation and halving')
    print('Fully synthetic; no actual setting, temperature, work limit or approval.')

if __name__=='__main__':
    main()
