from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

def need(x):
    if not x:
        raise ValueError('offline witness mismatch')

def check(row, entries):
    square=sum(x**2 for x in entries)
    weights=[]
    for stop in range(1,len(entries)+1):
        weights.append(sum(F(x*x,2**(stop-i)) for i,x in enumerate(entries[:stop])))
    expected=['arithmetic_only',max(map(abs,entries)),[min(entries),max(entries)],
              square,str(F(square,len(entries))),str(F(sum(entries),len(entries))),
              str(max([0,*weights])),str(weights[-1]),'unverified']
    keys='status peak extrema square_time rms_squared mean proxy_max proxy_end real_thermal'.split()
    need(set(row)==set(keys) and [row[k] for k in keys]==expected)

data=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(data)=={'scope','cards','grid'} and data['scope']=='synthetic-only')
raw={'cluster':(6,-6,0,0),'alternating':(6,0,-6,0),'all_high':(6,6,-6,-6),
     'steady_low':(3,3,3,3),'not_idle':(6,6,2,2),'zero':(0,0,0,0),
     'negative_only':(-3,-3,-3,-3)}
errors={'gap_middle':'gap','gap_end':'gap','overlap':'overlap_or_order',
        'invalid':'invalid_interval','outside':'outside_window','unknown':'unknown_torque'}
need(set(data['cards'])==set(raw)|set(errors))
for k,v in raw.items():
    check(data['cards'][k],v)
for k,v in errors.items():
    need(data['cards'][k]=={'status':v})
expected={','.join(map(str,v)):v for v in product((-3,0,2),repeat=4)}
need(set(data['grid'])==set(expected))
for k,v in expected.items():
    check(data['grid'][k],v)
print('13 cards and 81 independent weighted-history checks passed')
