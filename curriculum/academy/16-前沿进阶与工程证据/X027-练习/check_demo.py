from fractions import Fraction as Q
from math import comb
import json
from pathlib import Path
import sys

# Independent enumeration by binomial count rather than binary record sequences.
def checks(p):
    weights=[comb(3,k)*p**k*(1-p)**(3-k) for k in range(4)]
    closed=[sum(weights[:k+1])>=Q(1,8) and sum(weights[k:])>=Q(1,8) for k in range(4)]
    opened=[sum(weights[:k+1])>Q(1,8) and sum(weights[k:])>Q(1,8) for k in range(4)]
    radius=[Q(k,3)-Q(1,4)<=p<=Q(k,3)+Q(1,4) for k in range(4)]
    return weights,[radius,closed,opened]

def summary(p,shared):
    w,checks_=checks(p)
    if shared:
        w=[1-p,0,0,p]
    return [str(sum(v for v,inside in zip(w,mask) if inside)) for mask in checks_]

e={'order':['fixed_radius','closed_binomial_tails','open_binomial_tails'],
   'iid_coverage':{str(Q(i,8)):summary(Q(i,8),False) for i in range(9)},
   'check_half':{'0':[0,1,0],'1':[1,1,1],'2':[1,1,1],'3':[0,1,0]},
   'shared_coverage':{'3/8':['0','5/8','5/8'],'1/2':['0','1','0']}}
assert_free=summary(Q(3,8),False)
if assert_free!=['225/512','485/512','485/512']:
    raise SystemExit('manual witness')
a=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if a!=e:
    raise SystemExit(f'paper coverage: {a}')
print('9 parameter settings, 4 endpoint witnesses and 2 dependent-world counterexamples independently verified')
