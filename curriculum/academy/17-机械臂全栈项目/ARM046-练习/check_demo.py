from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent identifiability audit mismatch')

def exact(a,b):
    return {'status':'unique','rank':2,'solution':[str(a),str(b)]}

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','raw_named','cases','grid','holdout'} and o['scope']=='paper-only')
family={'status':'family','rank':1,'equation':['1','1','5'],'null_direction':['-1','1']}
expected={'three_poses':family,'scaled_same':family,'independent_alpha':exact(2,3),
          'independent_beta':exact(2,3),'equivalent_anchor':exact(2,3),
          'contradiction_rank1':{'status':'inconsistent','rank':1},
          'contradiction_rank2':{'status':'inconsistent','rank':2},
          'wrong_context':{'status':'wrong_context'},'duplicated':{'status':'duplicate'},
          'empty':{'status':'unidentified','rank':0},
          'only_beta':{'status':'family','rank':1,'equation':['0','1','3'],'null_direction':['1','0']}}
need(o['cases']==expected and set(o['raw_named'])==set(expected))
for k,result in o['cases'].items():
    rows=o['raw_named'][k]
    if result['status']=='unique':
        x,y=map(F,result['solution'])
        need(all(a*x+b*y==c for _,_,a,b,c in rows))
    if result['status']=='family':
        u,v=map(F,result['null_direction'])
        a,b,c=map(F,result['equation'])
        need(u!=0 or v!=0)
        for trial in (-2,0,3):
            x=(c/a if a else 0)+trial*u
            y=(c/b if not a else 0)+trial*v
            need(all(r*x+s*y==z for _,_,r,s,z in rows))
need(o['grid']=={f'{a},{b},{k}':exact(a,b)
                for a,b,k in product((-3,0,4),(-2,1,3),(-2,1,3))})
need(o['holdout']=={'raw_equivalent_angle':12,'predicted':'17'})
print('11 named observability cards / 27 exact cases / 1 held-out prediction passed')
