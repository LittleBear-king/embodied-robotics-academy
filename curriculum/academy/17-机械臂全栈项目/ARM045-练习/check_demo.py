from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent extrinsics audit mismatch')

def base(shift=(10,20,30), keys='ABCD'):
    return {'status':'exact','cost':'0','ties':1,'perm':[1,0,2],'sign':[-1,1,1],
            'translation':list(map(str,shift)),'residual':{k:['0','0','0'] for k in keys}}

def zcase(z,ds,score):
    row=base((10,20,z))
    row.update(status='inexact',cost=score,residual={k:['0','0',d] for k,d in zip('ABCD',ds)})
    return row

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','cases','grid','holdout'} and o['scope']=='synthetic-discrete-SO3')
swap={'status':'inexact','cost':'9/2','ties':1,'perm':[0,1,2],'sign':[-1,1,-1],
      'translation':['39/4','79/4','61/2'],'residual':{'A':['-1/4','-1/4','1/2'],
      'B':['3/4','-1/4','1/2'],'C':['-1/4','3/4','1/2'],'D':['-1/4','-1/4','-3/2']}}
need(o['cases']=={'full':base(),'reordered':base(),'planar':base(keys='ABC'),
      'collinear':{'status':'ambiguous','cost':'0','ties':4},
      'reflection_full':zcase('59/2',['-1/2','-1/2','-1/2','3/2'],'3'),
      'reflection_planar':base(keys='ABC'),'stretch':zcase('121/4',['1/4','1/4','1/4','-3/4'],'3/4'),
      'wrong_ids':{'status':'identity_contract'},'swap_labels':swap,
      'one_point':{'status':'ambiguous','cost':'0','ties':24}})
for row in o['cases'].values():
    if 'residual' not in row:
        continue
    r=[list(map(F,x)) for x in row['residual'].values()]
    need(all(sum(v)==0 for v in zip(*r)))
    need(sum(u*u for a in r for u in a)==F(row['cost']))
need(o['grid']=={','.join(map(str,t)):base(t) for t in product((-1,0,2),repeat=3)})
need(o['holdout']=={'source':[1,2,4],'result':['8','21','34']})
print('10 named extrinsics cards / 27 exact translation cases / 1 held-out point passed')
