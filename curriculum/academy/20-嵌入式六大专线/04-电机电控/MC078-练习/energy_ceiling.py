"""Synthetic energy ledger, no circuits, external inputs or device operations."""
from fractions import Fraction as Q
from itertools import product
from math import sqrt

def ceiling(squared_initial, cap, increments, edge):
    if cap is None or any(e is None for e in increments):
        return 'UNKNOWN'
    if cap<=0 or squared_initial<0 or edge<0:
        return 'INVALID'
    level=peak=squared_initial
    for e in increments:
        level+=2*e/cap
        if level<0:
            return 'INVALID'
        peak=max(peak,level)
    limit=edge**2
    return peak,level,'TOUCH' if peak==limit else 'ABOVE' if peak>limit else 'BELOW'

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

c=Q(470,10**6)
e=Q(15,1000)
a=ceiling(Q(144),c,[e,-e,e,-e],15)
b=ceiling(Q(144),c,[e,e,-e,-e],15)
eq(a,(Q(9768,47),144,'BELOW'))
eq(b,(Q(12768,47),144,'ABOVE'))
room=c*81/2
eq(room,Q(3807,200000))
eq(ceiling(Q(144),c,[room],15),(225,225,'TOUCH'))
eq(ceiling(Q(144),c,[None],15),'UNKNOWN')
eq(ceiling(Q(144),None,[room],15),'UNKNOWN')
eq(ceiling(Q(144),0,[room],15),'INVALID')
eq(ceiling(Q(4),Q(1),[-3],3),'INVALID')

# Independent closed-list enumeration works in joule domain and recomputes slices.
n=0
for steps in product(range(-2,3),repeat=5):
    flows=[Q(i,2) for i in steps]
    for cap,initial,edge in ((Q(1),Q(4),2),(Q(2),Q(9),3),(Q(3,2),Q(4),3)):
        initial_energy=cap*initial/2
        amounts=[initial_energy+sum(flows[:i]) for i in range(6)]
        if min(amounts)<0:
            want='INVALID'
        else:
            maximum=max(amounts)
            cutoff=cap*edge**2/2
            relation={-1:'BELOW',0:'TOUCH',1:'ABOVE'}
            sign=int(maximum>cutoff)-int(maximum<cutoff)
            want=(maximum*2/cap,amounts[-1]*2/cap,relation[sign])
        eq(ceiling(initial,cap,flows,edge),want)
        n+=1
print(f'MC078: {n} exact energy contrasts; peak pair {sqrt(a[0]):.3f}/{sqrt(b[0]):.3f}, both end 12')
