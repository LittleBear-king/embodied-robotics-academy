from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent pivot evidence mismatch')

def exact(p, n):
    return {'status':'exact','tip':list(map(str,p)),'pivot':['10','20','30'],
            'residual':[['0','0','0'] for _ in range(n)],'square_sum':'0'}

o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','raw_named','cards','grid','holdout'} and o['scope']=='synthetic-pivot-only')
card=exact((F(5,2),-1,3),4)
card.update(status='inconsistent',pivot=['21/2','20','30'],square_sum='2',
            residual=[['0','0','0'],['0','0','0'],['-1','0','0'],['1','0','0']])
expected={'full':exact((2,-1,3),4),'permuted':exact((2,-1,3),4),
          'three_poses':exact((2,-1,3),3),'about_x_only':{'status':'unidentifiable','axes':['x']},
          'zero_span':{'status':'unidentifiable','axes':['x','y','z']},'late_shift':card,
          'datum_switch':{'status':'datum_mismatch'},'bad_rotation':{'status':'orientation_contract'},
          'duplicated':{'status':'duplicate'}}
need(o['cards']==expected)
need(set(o['raw_named'])==set(expected))
# Check the reported signed equations against every valid original row and
# verify normal-equation orthogonality without using group means.
for k,v in o['cards'].items():
    if 'residual' not in v:
        continue
    p=list(map(F,v['tip'])); c=list(map(F,v['pivot']))
    rows=o['raw_named'][k]
    residual=[[a*b+t-w for a,b,t,w in zip(r,p,t,c)] for i,d,r,t in rows]
    need(residual==[list(map(F,e)) for e in v['residual']])
    for j in range(3):
        need(sum(e[j] for e in residual)==0)
        need(sum(row[2][j]*e[j] for row,e in zip(rows,residual))==0)
need(o['grid']=={','.join(map(str,v)):exact(v,4) for v in product((-2,0,3),repeat=3)})
need(o['holdout']=={'r':[[0,-1,0],[1,0,0],[0,0,1]],'t':[9,18,27],'prediction':['10','20','30']})
print('9 named pivot cards / 27 exact synthetic parameter sets passed')
