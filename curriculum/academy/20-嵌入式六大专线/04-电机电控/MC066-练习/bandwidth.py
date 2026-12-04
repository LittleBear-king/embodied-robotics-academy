from fractions import Fraction as F
from itertools import product
from math import atan, degrees, isclose, sqrt


def gain_squared(a,k,w):
    if min(a,k)<=0 or w<0:
        raise ValueError('invalid scale')
    a,k,w=map(F,(a,k,w))
    return (a*k)**2/((a*k-w*w)**2+(a*w)**2)


def inner_squared(a,w):
    return F(a*a,a*a+w*w)


def corner(a,k):
    if min(a,k)<=0:
        raise ValueError('invalid scale')
    c=a*a-2*a*k
    root=sqrt(c*c+4*(a*k)**2)
    z=2*(a*k)**2/(root+c) if c>=0 else (root-c)/2
    return sqrt(z)


def direct(a,k,w):
    # Solve the two frequency-domain subsystem equations via complex division.
    g=a/(a+1j*w)
    if w==0:
        return 1.0
    speed=g/(1j*w)
    return abs(k*speed/(1+k*speed))**2


def close(got,want,tol=1e-11):
    if not isclose(got,want,rel_tol=tol,abs_tol=tol):
        raise AssertionError((got,want))


if __name__=='__main__':
    close(gain_squared(4,1,1),F(16,25))
    close(gain_squared(1,1,1),1)
    close(inner_squared(4,1),F(16,17))
    close(corner(4,1),sqrt(-4+4*sqrt(2)))
    # A peaking example: target unity DC and a finite gain above one.
    close(gain_squared(1,1,F(1,2)),F(16,13))
    for args in ((0,1,0),(1,0,0),(1,1,-1)):
        try:
            gain_squared(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid scale')
    close(gain_squared(12,3,3),gain_squared(4,1,1))
    close(corner(12,3),3*corner(4,1))
    close(gain_squared(4,1,0),1)
    close(inner_squared(1,1),F(1,2))
    close(atan(1/4)+atan(4),2*atan(1))
    n=0
    for a,k,w in product(range(1,13),range(1,9),range(25)):
        w=F(w,4)
        close(gain_squared(a,k,w),direct(a,k,w))
        n+=1
    for a,k in product(range(1,13),range(1,9)):
        lo,hi=0.0,float(a+k)
        while direct(a,k,hi)>0.5:
            hi*=2
        for _ in range(64):
            mid=(lo+hi)/2
            if direct(a,k,mid)>0.5:
                lo=mid
            else:
                hi=mid
        close(corner(a,k),(lo+hi)/2)
    print('a=4 k=1: inner power 16/17, nested power 16/25 at ideal corner')
    print('inner phase degrees at ideal corner:',round(degrees(-atan(1/4)),6))
    print('independent complex points:',n,'independent corner brackets:',12*8)
