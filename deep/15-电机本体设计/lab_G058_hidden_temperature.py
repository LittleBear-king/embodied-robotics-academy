"""Synthetic feasible intervals from shell-only observations, not actual material limits."""
from fractions import Fraction as F
from itertools import product

S=(F(2),F(5,2))
RW=(F(1),F(3))
PW=(F(1,4),F(1))
RA=F(2)
DIFF=(F(1,2),F(1))

def state(s,r,p):
    pc=s/RA-p
    assert pc>=0
    w=s+r*p
    assert (w-s)/r==p and (w-s)/r+pc==s/RA
    return w,pc

def line_slope(s,r,w,pc,cap):
    return (((w-s)/r)+pc-s/RA)/cap

def main():
    # Monotonic analytic extremal formula vs enumeration with energy balance.
    lower=S[0]+RW[0]*PW[0]
    upper=S[1]+RW[1]*PW[1]
    vals=[state(s,r,p)[0] for s,r,p in product(S,RW,PW)]
    assert (min(vals),max(vals))==(lower,upper)==(F(9,4),F(11,2))
    same_shell=[state(F(2),F(2),p) for p in (F(1,4),F(3,4))]
    assert same_shell==[(F(5,2),F(3,4)),(F(7,2),F(1,4))]
    # New, independent hypothetical observation constrains the differential itself.
    narrowed=[state(s,F(2),d/2)[0] for s,d in product(S,DIFF)]
    assert (min(narrowed),max(narrowed))==(S[0]+DIFF[0],S[1]+DIFF[1])
    slopes=[line_slope(F(2),F(2),w,F(1,4),1) for w,_ in same_shell]
    assert slopes==[F(-1,2),F(0)]
    for (w,_),ds in zip(same_shell,slopes):
        assert w==F(2)+F(2)*(ds+F(2)/RA-F(1,4))
    # Unknown cross-correlation: constrained manifold, not a box.
    constrained=[]
    for j in range(7):
        p=F(1,4)+j*F(1,8)
        r=F(7,2)-2*p
        constrained.append(state(F(2),r,p)[0])
    assert max(constrained)==F(113,32)<upper
    print('PASS: independent bound/corner balance, same shell not same hotspot, conditional narrowing')
    print('Synthetic shell-only region:',lower,upper,'with difference observation:',min(narrowed),max(narrowed))
    print('No actual insulation, magnet temperature, alarm or product approval.')

if __name__=='__main__':
    main()
