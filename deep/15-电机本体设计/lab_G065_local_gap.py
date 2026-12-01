"""Manufactured circle rays, bounded tolerances and a finite sign model only."""
from fractions import Fraction as F
from itertools import product
from math import cos,sin,pi,sqrt

S,R=F(8),F(6)

def ray(theta,ex,ey):
    along=ex*cos(theta)+ey*sin(theta)
    per=-ex*sin(theta)+ey*cos(theta)
    return float(S)-along-sqrt(float(R)**2-per*per)

def main():
    ex,ey=F(3,20),F(1,5)
    e=sqrt(float(ex*ex+ey*ey))
    exact=float(S-R)-e
    assert exact==1.75
    n=1024
    vals=[ray((j+.5)*2*pi/n,ex,ey) for j in range(n)]
    got=min(vals)
    assert 0<got-exact<1e-5
    assert min(vals)<sum(vals)/len(vals)<max(vals)
    d=F(1,8)
    offsets=(F(1,4),F(1,8),F(1,16))
    gaps=[S-R+i*d-abs(sum(s*a for s,a in zip(sg,offsets)))
          for i in (-1,1) for sg in product((-1,1),repeat=3)]
    worst=S-R-d-sum(offsets)
    assert min(gaps)==worst==F(23,16)
    cap=F(3,2)
    independent=sum(g<cap for g in gaps),len(gaps)
    # Same marginals, but the three offset signs now move together.
    tied=[S-R+i*d-abs(s*sum(offsets)) for i,s in product((-1,1),repeat=2)]
    correlated=sum(g<cap for g in tied),len(tied)
    assert independent==(2,16) and correlated==(2,4)
    assert min(tied)==worst
    print('PASS: support-direction minimum, dense ray comparison, worst vs two sign laws')
    print('synthetic local min',exact,'shifted scan',round(got,8),'worst',worst)
    print('finite toy below-criterion count',independent,correlated)
    print('No actual dimensions, running clearance, machining tolerance or approval.')

if __name__=='__main__':
    main()
