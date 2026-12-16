from fractions import Fraction as Q
from itertools import product

# Immutable printed card IDs, binary labels under each edition.
OLD = {'a':1,'b':1,'c':1,'d':0,'e':0,'f':0,'g':1,'h':1}
NEW = {'a':1,'b':0,'c':1,'d':1,'e':1,'f':0,'i':0,'j':0}

def avg(d, k):
    return Q(sum(d[i] for i in k),len(k))

def partition(x,y):
    c = x.keys() & y.keys()
    if not c:
        raise ValueError('comparison bridge absent')
    left, right = x.keys()-c, y.keys()-c
    flips = tuple(sum((x[i],y[i])==s for i in c) for s in product((0,1),repeat=2))
    a,b = avg(x,x),avg(y,y)
    u,v = avg(x,c),avg(y,c)
    return (c,left,right,flips),(a,b,u,v),(u-a,v-u,b-v)

def scan(rows):
    # Tag counts without generating intersections or averages for individual subsets.
    states = [{},{},{}]
    for k,a,b in rows:
        if a is not None and b is not None:
            states[0][k] = (a,b)
        elif a is not None:
            states[1][k] = a
        elif b is not None:
            states[2][k] = b
    both,left,right = states
    n = len(both)
    if not n:
        raise ValueError('comparison bridge absent')
    f = [0]*4
    for a,b in both.values():
        f[2*a+b] += 1
    ox,ny = f[2]+f[3], f[1]+f[3]
    n0,n1 = n+len(left), n+len(right)
    extra0,extra1 = sum(left.values()),sum(right.values())
    a,b,u,v = Q(ox+extra0,n0),Q(ny+extra1,n1),Q(ox,n),Q(ny,n)
    return (set(both),set(left),set(right),tuple(f)),(a,b,u,v),(
        Q(ox*len(left)-n*extra0,n*n0),
        Q(f[1]-f[2],n),
        Q(n*extra1-ny*len(right),n*n1),
    )

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

base = partition(OLD,NEW)
keys = OLD.keys()|NEW.keys()
need(base == scan((k,OLD.get(k),NEW.get(k)) for k in keys),'toy cross-check')
need(base[0][3] == (1,2,1,2), 'transition table')
need(base[1] == (Q(5,8),Q(1,2),Q(1,2),Q(2,3)), 'denominators')
need(base[2] == (Q(-1,8),Q(1,6),Q(-1,6)), 'telescoping effects')
# Reusing a key or bypassing a version can shrink an actual relabel event to no change.
wrong = dict(NEW)
wrong['b'],wrong['d'] = wrong['d'],wrong['b']
fault = partition(OLD,wrong)
need(base[1:] == fault[1:] and fault[0][3] != base[0][3], 'marginal negative control')
for method in (lambda: partition({'x':1},{'y':0}),
               lambda: scan((('x',1,None),('y',None,0)))):
    try:
        method()
    except ValueError:
        pass
    else:
        raise RuntimeError('disjoint editions were bridged')
n=0
for rows in product(tuple(product((None,0,1),repeat=2)),repeat=3):
    if not any(a is not None and b is not None for a,b in rows):
        continue
    tagged = tuple((i,a,b) for i,(a,b) in enumerate(rows))
    x = {i:a for i,a,b in tagged if a is not None}
    y = {i:b for i,a,b in tagged if b is not None}
    p = partition(x,y)
    need(p == scan(tagged),'exhaustive bridge check')
    need(sum(p[2])==p[1][1]-p[1][0],'telescoping check')
    n+=1
print('table / means:', base[0][3], base[1])
print('bridge / total:', base[2], sum(base[2]))
print('mismatch despite same marginal:', fault[0][3])
print('exact finite cases:', n)
# Cross-version labels not observed: exhaust every binary completion.
missing_new = {Q(4+sum(x),8) for x in product((0,1),repeat=2)}
missing_old = {Q(3+sum(x),8) for x in product((0,1),repeat=2)}
need(missing_new == {Q(1,2),Q(5,8),Q(3,4)}, 'old range with new rule')
need(missing_old == {Q(3,8),Q(1,2),Q(5,8)}, 'new range with old rule')
print('cross-version completion ranges:', (min(missing_new),max(missing_new)),
      (min(missing_old),max(missing_old)))
