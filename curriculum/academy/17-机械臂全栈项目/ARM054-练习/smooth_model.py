"""Fictional scalar laws and three exact DFT bins, without any I/O."""
from fractions import Fraction as Q

def exact(x):
    if type(x) not in (int,Q):
        raise ValueError("exact rational scalar required")
    return Q(x)

def scale_inputs(kind, length, time):
    L,T=exact(length),exact(time)
    if kind not in (5,7) or type(kind) is not int or L<=0 or T<=0:
        raise ValueError("unsupported paper shape")
    return L,T

def state(kind,length,time,u):
    L,T=scale_inputs(kind,length,time)
    u=exact(u)
    if not 0<=u<=1:
        raise ValueError("outside the paper interval")
    v=1-u
    w=u*v
    if kind==5:
        s=10*u**3-15*u**4+6*u**5
        ds=30*w**2
        dds=60*w*(1-2*u)
        ddds=60*(1-6*w)
    else:
        s=35*u**4-84*u**5+70*u**6-20*u**7
        ds=140*w**3
        dds=420*w**2*(1-2*u)
        ddds=840*w*(1-5*w)
    return L*s,L*ds/T,L*dds/T**2,L*ddds/T**3

def peak_accel_squared(kind,length,time):
    L,T=scale_inputs(kind,length,time)
    return (Q(100,3) if kind==5 else Q(7056,125))*L**2/T**4

def jerk_energy(kind,length,time):
    L,T=scale_inputs(kind,length,time)
    return (720 if kind==5 else 1120)*L**2/T**5

def spectrum(kind,length,time,N):
    scale_inputs(kind,length,time)
    if type(N) is not int or N%4 or not 4<=N<=64:
        raise ValueError("paper window is a fixed finite grid divisible by four")
    a=tuple(state(kind,length,time,Q(i,N))[2] for i in range(N))
    phases=((1,0),(0,-1),(-1,0),(0,1))
    bins=[]
    for k in (0,N//4,N//2):
        stride=k*4//N
        real=sum(value*phases[(stride*i)%4][0] for i,value in enumerate(a))/N
        imag=sum(value*phases[(stride*i)%4][1] for i,value in enumerate(a))/N
        bins.append((k,real,imag))
    return tuple(bins)
