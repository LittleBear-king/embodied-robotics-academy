from fractions import Fraction as Q
from itertools import accumulate, product

OBS = {0:2, 2:6, 4:8}
CAP = 12
LAST = 6
def fits(y):
    return all(y[x] == v for x,v in OBS.items())

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def unrestricted(t):
    return (0,CAP) if t > max(OBS) else (OBS[t], OBS[t])

def monotone(t):
    return (OBS[4], CAP)

def secant(t):
    return (OBS[4], min(CAP, OBS[4] + (t-4)*Q(OBS[4]-OBS[2],2)))

def brackets(samples, t):
    return min(y[t] for y in samples), max(y[t] for y in samples)

# Direct finite integer score curves over the four unobserved positions.
curves = []
for y1,y3,y5,y6 in product(range(CAP+1), repeat=4):
    curves.append((2,y1,6,y3,8,y5,y6))
rising = [y for y in curves if all(a<=b for a,b in zip(y,y[1:]))]
bending = [y for y in rising if all(b-a >= c-b for a,b,c in zip(y,y[1:],y[2:]))]
need(len(curves)==13**4 and bool(bending), 'enumeration')
# An independent enumeration uses increments instead of candidate scores.
increment_curves = set()
for d in product(range(5), repeat=LAST):
    if list(d) != sorted(d,reverse=True):
        continue
    y = tuple(accumulate(d,initial=OBS[0]))
    if fits(y) and y[-1]<=CAP:
        increment_curves.add(y)
need(increment_curves == set(bending), 'independent admissible curves')
for t in (5,6):
    pairs = tuple(brackets(xs,t) for xs in (curves,rising,bending))
    need(pairs == (unrestricted(t),monotone(t),secant(t)), 'closed form')
    print(t, pairs)
plateau = (2,4,6,7,8,8,8)
ramp = (2,4,6,7,8,9,10)
jump = (2,4,6,7,8,12,12)
fall = (2,4,6,7,8,7,0)
need(plateau in bending and ramp in bending, 'sharp endpoints')
need(jump in rising and jump not in bending, 'reject post-knot acceleration')
need(fall in curves and fall not in rising, 'reject drop only with shape assumption')
xs = list(OBS)
ys = list(OBS.values())
xbar,ybar = Q(sum(xs),3),Q(sum(ys),3)
slope = sum((x-xbar)*(y-ybar) for x,y in OBS.items())/sum((x-xbar)**2 for x in xs)
intercept = ybar - slope*xbar
need((intercept, slope,intercept+6*slope) == (Q(7,3),Q(3,2),Q(34,3)),
     'affine calculation')
def quadratic(x):
    return 2+Q(5,2)*x-Q(1,4)*x*x
need(all(quadratic(x)==y for x,y in OBS.items()) and quadratic(6)==8
     and quadratic(8)==6, 'exact fit, nonmonotonic extrapolation')
print('curves / monotone / concave:', len(curves),len(rising),len(bending))
print('affine / quadratic at 6:', intercept+6*slope, quadratic(6))
for observed, successors in ((8,{8}), (9,{9,10})):
    need({y[6] for y in bending if y[5]==observed} == successors,
         'joint next-point bounds')
need({j: sum(y[6]==j for y in bending) for j in (8,9,10)} == {8:3,9:2,10:2},
     'admissible score counts')
need(intercept+8*slope == Q(43,3) > CAP,'affine extrapolation breaches cap')
