"""Exact PPO-style actor surrogate on four fabricated rows; no training dependencies."""
from collections import Counter
from fractions import Fraction as F
from itertools import permutations

OLD, EPS, ETA = F(1,2), F(1,5), F(1,30)
ROWS = {'a': ('x',2), 'b': ('x',-1), 'c': ('y',3), 'd': ('y',-2)}

def prob(p,a):
    return p if a == 'x' else 1-p

def term(p, old, key):
    a, adv = ROWS[key]
    r = prob(p,a)/prob(old,a)
    return min(r*adv, min(1+EPS,max(1-EPS,r))*adv)

def slope(p, old, key):
    a, adv = ROWS[key]
    r = prob(p,a)/prob(old,a)
    if adv>0 and r >= 1+EPS or adv<0 and r <= 1-EPS:
        return F(0)
    return F(adv if a=='x' else -adv)/prob(old,a)

def run(epochs, replace_old=False):
    p = OLD
    trace = []
    for batches in epochs:
        keys = ''.join(batches)
        if len(keys)!=len(ROWS) or set(keys)!=set(ROWS) or not all(batches):
            raise ValueError("each complete epoch must use each original row once")
        for keys in batches:
            d = p if replace_old else OLD
            g = sum(slope(p,d,key) for key in keys)/len(keys)
            next_p = p + ETA*g
            if not 0 < next_p < 1:
                raise ValueError("probability left open unit interval")
            trace.append((keys,p,d,g,next_p))
            p=next_p
    return trace

def main():
    for schedule in [('abcd',),('ab','cd'),('ad','bc'),tuple('abcd'),tuple('adbc'),tuple('cbad')]:
        trace=run((schedule,))
        print('schedule',','.join(schedule), 'p', ' '.join(str(row[-1]) for row in trace))
    outcomes=Counter(run((x,))[-1][-1] for x in permutations(ROWS))
    print('24 endpoints', ' '.join(f'{k}:{v}' for k,v in sorted(outcomes.items())))
    for epoch in (('ab','cd'),('ad','bc')):
        for replace in (False,True):
            print('two epochs',','.join(epoch),replace,' '.join(str(z[-1]) for z in run((epoch,epoch),replace)))
    p=F(19,30)
    print('same p same action',p,'slopes a,b',slope(p,OLD,'a'),slope(p,OLD,'b'))
    print('ab/cd correct vs rolling',run((('ab','cd'),))[-1][-1],run((('ab','cd'),),True)[-1][-1])
    # Exact gradient accumulation on the unchanged checkpoint.
    g3=(slope(OLD,OLD,'a')+slope(OLD,OLD,'b')+slope(OLD,OLD,'c'))/3
    g1=slope(OLD,OLD,'d')
    print('three+one each gradient',g3,g1,'weighted',(3*g3+g1)/4,'equal-groups',(g3+g1)/2)
if __name__=='__main__':
    main()
