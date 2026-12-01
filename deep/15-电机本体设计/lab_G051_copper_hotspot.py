"""Synthetic resistance and current-square accounting, no actual motor rating."""
from fractions import Fraction as F

ALPHA=F(1,250)   # Toy linear coefficient, not supplied material data.
RCOLD=[F(1,8),F(3,8)]
DT_UNIFORM=[F(40),F(40)]
DT_HOTSPOT=[F(100),F(20)]
THREE_WIRE_STATES=((2,-1,-1),(-2,1,1),(-1,3,-2),(1,-3,2))

def segments(dt):
    assert len(dt)==len(RCOLD)
    return [r*(1+ALPHA*t) for r,t in zip(RCOLD,dt)]

def avg(v):
    return sum(v)/len(v)

def main():
    uniform=segments(DT_UNIFORM)
    hot=segments(DT_HOTSPOT)
    assert sum(uniform)==sum(hot)==F(29,50)
    assert max(DT_HOTSPOT)>max(DT_UNIFORM)
    inferred=(sum(hot)/sum(RCOLD)-1)/ALPHA
    assert inferred==sum(r*t for r,t in zip(RCOLD,DT_HOTSPOT))/sum(RCOLD)==40
    r_phase=[F(29,50),F(31,50),F(33,50)]
    itt2=[avg([F(row[j]**2) for row in THREE_WIRE_STATES]) for j in range(3)]
    assert all(sum(row)==0 for row in THREE_WIRE_STATES)
    direct=avg([sum(r*i*i for r,i in zip(r_phase,row)) for row in THREE_WIRE_STATES])
    split=sum(r*i2 for r,i2 in zip(r_phase,itt2))
    assumed_balanced=3*r_phase[0]*itt2[0]
    assert direct==split==F(31,5) and direct!=assumed_balanced
    # Separate two-state algebra: matching time averages do not preserve covariance.
    r=[F(1,2),F(3,5)]
    i2=[F(1),F(9)]
    co=avg([x*y for x,y in zip(r,i2)])
    assert co-avg(r)*avg(i2)==F(1,5)
    # Unexcited third port ideal terminal resistances (balanced branches).
    rs=F(3,7)
    assert 2*rs==F(6,7)
    assert 1/(1/rs+1/(2*rs))==F(2,7)
    print('PASS: weighted temperature/hidden hotspot, phase-square equality, covariance, topology')
    print('Synthetic phase R (both profiles):',sum(hot),'inferred delta T:',inferred)
    print('Different max delta T:',max(DT_UNIFORM),'vs',max(DT_HOTSPOT))
    print('Synthetic unbalanced phase sum:',split,'wrong balanced shortcut:',assumed_balanced)
    print('No vendor parameters or continuous-duty rating.')

if __name__=='__main__':
    main()
