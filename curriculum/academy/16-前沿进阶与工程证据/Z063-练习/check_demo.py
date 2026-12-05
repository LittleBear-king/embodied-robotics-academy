from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,hashlib,sys
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def basis_cup(a,b,c,d,fx,fy):
    return a*fx+c*fy, b*fx+d*fy
def work_four(a,b,c,d,fx,fy,u,v):
    return a*fx*u+b*fx*v+c*fy*u+d*fy*v
def verify(z):
    ck(set(z)=={'schema','scope','scalar','matrix','scaled','rank_one','reaction','branch',
                'finite','rotation','grid'} and z['schema']=='Z063.paper.v1'
                and z['scope']=='synthetic-work-only','schema')
    ck(z['scalar']=={
       'positive':dict(output_step='3',projected='6',balance='-6',work='12',reciprocal='2/3'),
       'negative':dict(output_step='-1',projected='-2',balance='2',work='-4',reciprocal='-2'),
       'zero':dict(output_step='0',projected='0',balance='0',work='0',reciprocal=None)},'scalar cards')
    ck(z['matrix']==dict(output_step=['3','5'],projected=['6','-10'],work='2'),'nonsymmetric card')
    ck(z['scaled']==dict(output_step=['6','5/2'],projected=['6','-10'],work='2'),'scaled force dual')
    ck(z['rank_one']=={'first':['3','6'],'second':['3','6'],'invisible':['0','0'],
                      'target_1_0':'incompatible','input_null':['0','0']},'rank one')
    for f,w in (((3,0),(3,6)),((1,1),(3,6)),((-2,1),(0,0))):
        ck(basis_cup(1,2,2,4,*f)==w,'rank one independent')
    ck(z['reaction']==dict(R=['-3','2'],tangent=['2','3'],work='0',nonadmissible_work='2')
       and -3*2+2*3==0,'constraint work')
    br={}
    for y in (4,-4):
        # With dx=1/2, solve 3 dx + y dy=0; balance is opposite projected action.
        u,v=F(1,2),F(-3,2*y)
        ck(-3*(u-1)+y*v==0,'right rod tangent')
        br[str(y)]=dict(m=str(v),Q=str(v*8),balance=str(-v*8),work=str(v*8))
    ck(br==z['branch'],'branch signs')
    ck(z['finite']==dict(square_step='1/4',local_work='0',finite_work='1/2',
                         unit_path_forward='2',unit_path_back='-2',axis_first=['1','-1']),'finite work')
    ck(z['rotation']==dict(generalized='-5',radial='0',rotated='-5'),'torque cross')
    code=hashlib.sha256()
    n=zero=0
    vels=((-2,1),(0,0),(1,0),(0,1),(2,-3))
    forces=((1,0),(0,1),(0,0),(-2,1),(F(3,2),-2))
    for (a,b,c,d),(u,v),(fx,fy) in product(product(range(-2,3),repeat=4),vels,forces):
        A,B=basis_cup(a,b,c,d,fx,fy)
        W=work_four(a,b,c,d,fx,fy,u,v)
        ck(W==A*u+B*v,'four-term pairing')
        code.update(f'{A};{B};{W}\n'.encode('ascii'))
        zero+=W==0
        n+=1
    ck(z['grid']==[n,zero,code.hexdigest()] and n==15625,'independent pairing sequence')
    print('OK: scalar, matrix, rank, reaction, branch, rotation and finite-work cards; 15625 exact pairings')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    verify(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
