"""Dimensionless paper exercise: no devices, no clocks, no external inputs."""
from fractions import Fraction as F
from itertools import product

def budget(v, t, a, b, allowance):
    if min(v, t, a, allowance) < 0 or b <= 0:
        raise ValueError("invalid bound")
    u = v + a*t
    return v*t + a*t*t/2 + u*u/(2*b) + allowance

def classify(gap, v, t, a, b, allowance):
    if any(x is None for x in (gap, v, t, a, b, allowance)):
        return 'UNKNOWN'
    value = budget(v,t,a,b,allowance)
    return 'INSIDE' if gap > value else 'TOUCH' if gap == value else 'OVER'

def expect(actual, expected):
    if actual != expected:
        raise RuntimeError((actual, expected))

# Expected constants calculated by hand, not imported from the candidate function.
for g, want in [(29,'OVER'), (30,'TOUCH'), (31,'INSIDE'), (None,'UNKNOWN')]:
    expect(classify(g,F(4),F(2),F(1),F(1),F(2)),want)
expect(budget(F(4),F(2),F(1),F(1),F(2)),30)
expect(classify(31,F(4),F(2),F(1),None,F(2)),'UNKNOWN')
for bad in [(0,0,0,0,0), (0,-1,0,1,0), (0,0,-1,1,0), (0,0,0,1,-1)]:
    try:
        budget(*map(F,bad))
    except ValueError:
        pass
    else:
        raise RuntimeError(('invalid accepted', bad))

# Independent exact geometry: integrate affine speeds as trapezoid areas
# over arbitrary rational cuts; sum a deceleration triangle on a separate grid.
count = 0
for v,t,a,b,e,n in product(range(6),range(4),range(4),range(1,5),range(3),range(1,6)):
    v,t,a,b,e = map(F,(v,t,a,b,e))
    delay_knots = [v + a*t*i/n for i in range(n+1)]
    u = delay_knots[-1]
    brake_time = u/b
    brake_knots = [u*(n-i)/n for i in range(n+1)]
    area = sum((x+y)*t/(2*n) for x,y in zip(delay_knots,delay_knots[1:]))
    area += sum((x+y)*brake_time/(2*n) for x,y in zip(brake_knots,brake_knots[1:]))
    expect(budget(v,t,a,b,e),area+e)
    for margin, state in [(F(-1,8),'OVER'),(0,'TOUCH'),(F(1,8),'INSIDE')]:
        expect(classify(area+e+margin,v,t,a,b,e),state)
    count += 1

# Synthetic excursions for the distinct prefix vs endpoint claim.
for trace, maximum, end in [([0,2,5,4],5,4),([0,2,4,4],4,4)]:
    expect(max(trace),maximum)
    expect(trace[-1],end)
print(f'MC069: exact geometry {count} cases; strict boundary and missing-evidence checks passed')
