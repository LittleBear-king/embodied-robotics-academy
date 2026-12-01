"""Paper-only point-mass vectors and residual allowances. No rotor sizing."""
from fractions import Fraction as F

# label, arbitrary dimensionless mass, center-to-point vector
POINTS=(('a',F(1,2),(F(2),F(0))),('b',F(1,2),(F(-2),F(0))),
        ('c',F(1,3),(F(0),F(3))),('d',F(1,3),(F(0),F(-3))))
W2=F(4)
UPPER_EXTRA=F(1,2)

def demand(m,xy):
    return tuple(m*W2*z for z in xy)

def status(capacity_lo, capacity_hi, known_demand, extra_hi):
    if extra_hi is None or capacity_lo is None or capacity_hi is None:
        return 'unresolved'
    if capacity_hi<known_demand:
        return 'toy_conflict'
    if capacity_lo>=known_demand+extra_hi:
        return 'toy_bound_pass'
    return 'overlap_unresolved'

def main():
    vectors=[demand(m,xy) for _,m,xy in POINTS]
    assert all(sum(v[j] for v in vectors)==0 for j in range(2))
    assert all(abs(x)+abs(y)==4 for x,y in vectors)
    for (_,m,xy),(fx,fy) in zip(POINTS,vectors):
        # Independent acceleration ratio and dot/cross projections.
        assert fx*xy[1]-fy*xy[0]==0
        assert fx*xy[0]+fy*xy[1]==m*W2*(xy[0]**2+xy[1]**2)>0
        doubled=tuple(m*(2**2)*W2*z for z in xy)
        assert doubled==(4*fx,4*fy)
    assert status(F(5),F(6),F(4),UPPER_EXTRA)=='toy_bound_pass'
    assert status(F(3),F(7,2),F(4),UPPER_EXTRA)=='toy_conflict'
    assert status(F(17,4),F(5),F(4),UPPER_EXTRA)=='overlap_unresolved'
    assert status(F(5),F(6),F(4),None)=='unresolved'
    print('PASS: vector projections and cancellation, demand scaling, interval and missing-data states')
    print('Synthetic local demand vectors:',vectors)
    print('No real rotor, material, construction, speed, containment or approval.')

if __name__=='__main__':
    main()
