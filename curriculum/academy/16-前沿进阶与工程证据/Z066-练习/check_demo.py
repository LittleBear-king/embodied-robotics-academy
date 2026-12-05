from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
CASES={
'center':(6,5,0,0,'inside'),'inside':(6,5,F(1,2),F(1,2),'inside'),
 'rim':(6,5,F(3,5),F(4,5),'boundary'),'corner':(6,5,1,1,'outside'),
 'zero':(5,5,0,0,'boundary'),'zero_bad':(5,5,F(1,2),0,'outside'),
 'too_small':(4,5,0,0,'impossible')}
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def contains(R,r,u,v):
    if R<r: return 'impossible'
    z=u*u+v*v
    lhs=R*R-r*r-z
    rhs=4*r*r*z
    if lhs<0 or lhs*lhs<rhs: return 'outside'
    return 'boundary' if lhs*lhs==rhs else 'inside'
def extrema(Rs,rs):
    dif=[a-b for a,b in product(Rs,rs)]
    return list(map(str,(min(dif),max(dif))))
def validate(z):
    ck(set(z)=={'schema','scope','cases','projection','dimensions','image','closure','nonlinear','grid'}
       and z['schema']=='Z066.paper.v1' and z['scope']=='synthetic-disk-only','schema')
    ck(set(z['cases'])==set(CASES),'case set')
    for key,(R,r,u,v,s) in CASES.items():
        kind=contains(R,r,u,v)
        expected=dict(radial=str(R-r),diameter_diff=str(2*R-2*r),offset2=str(u*u+v*v),
                      kind=kind,unique_normal=(kind=='boundary' and bool(u or v)))
        ck(s==kind and z['cases'][key]==expected,key+' disk')
    P=z['projection']
    ck(P==dict(dir=['3/5','4/5'],single=['-1','1'],pair=['-2','2'],
                opposites=[['-3/5','-4/5'],['3/5','4/5']],difference='2',
                same_state='0',nonunit_one_side='5'),'bounds')
    a,b=tuple(map(F,P['dir']))
    p,q=[list(map(F,l)) for l in P['opposites']]
    ck(a*(q[0]-p[0])+b*(q[1]-p[1])==2 and sum(x*x for x in p)==sum(x*x for x in q)==1,'opposite witnesses')
    allz=extrema((F(29,5),6),(F(24,5),5))
    mixed=extrema((4,5),(F(9,2),F(11,2)))
    delta=(F(-1,5),F(1,5))
    shared=[6+d-(5+d) for d in delta]
    other=extrema([6+d for d in delta],[5+d for d in delta])
    ck(z['dimensions']==dict(all=allz,supports_one_for_all=False,supports_one_for_some=True,mixed=mixed,
       mixed_conditioned=['0','1/2'],shared=list(map(str,shared)),unknown_relation_outer=other),'dimensions')
    ck(z['image']=={'horizontal':'5/2','vertical':'3/2','horizontal_witness':[['1','0'],['0','-1/2']],
       'horizontal_output':['5/2','0'],'corner_joint':False,'identity_independent':'2',
       'identity_shared_opposite':'0','identity_shared_same':'2'},'image')
    x,y=map(F,z['image']['horizontal_witness'][0])
    u,v=map(F,z['image']['horizontal_witness'][1])
    ck(x*x+y*y==1 and u*u+v*v==F(1,4) and (2*x-v,y+u)==(F(5,2),0),'image witness')
    ck(z['closure']=={
      '0':dict(exists=True,all_exact=False,best='0',worst='3/2',shared_equals_exists=True),
      '3/2':dict(exists=True,all_exact=False,best='0',worst='3',shared_equals_exists=False),
      '8/5':dict(exists=False,all_exact=False,best='1/10',worst='31/10',shared_equals_exists=False)},'quantifiers')
    ck(z['nonlinear']==dict(linear='1/2',quadratic_remainder_bound='1/8',endpoint='5/8'),'remainder')
    xy=(F(-2),F(-1),F(-1,2),F(0),F(1,2),F(1),F(2))
    vals=(F(1,2),F(1),F(2),F(3),F(4))
    code=[]
    for R,r,u,v in product(vals,vals,xy,xy):
        code.append(('impossible','outside','boundary','inside').index(contains(R,r,u,v)))
    ck(z['grid']==[len(code),hashlib.sha256(bytes(code)).hexdigest()] and len(code)==1225,'independent grid')
    print('OK: 7 disk states, projection/dimension/image/closure cards, 1225 independent containment cases')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
