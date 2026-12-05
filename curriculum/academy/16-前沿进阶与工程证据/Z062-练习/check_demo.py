from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,hashlib,sys
cards={
 'main':((9,3,5,5,1,0),[('6','4'),('6','-4')]),
 'opposite':((9,3,5,5,-1,0),[]),
 'external':((9,3,5,7,-1,0),[('2','0')]),
 'internal':((9,3,8,2,1,0),[('11','0')]),
 'coincident':((3,3,5,5,1,0),[]),
 'coincident_unequal':((3,3,5,4,1,0),[]),
 'oblique':((6,5,F(25,8),F(25,8),F(3,5),F(4,5)),[('6','25/8'),('3','7/8')]),
 'mirror':((6,5,F(25,8),F(25,8),F(3,5),F(-4,5)),[('3','-7/8'),('6','-25/8')]),
 'middle':((9,3,5,5,0,1),[('5','3'),('4','0')]),
 'radical':((9,3,4,4,1,0),[]),
 'nested':((9,3,9,2,1,0),[])}
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def kind(s,t,R2):
    if R2==0: return 'coincident' if s==t else 'none'
    if R2<(s-t)**2 or R2>(s+t)**2: return 'none'
    return 'tangent' if R2 in ((s-t)**2,(s+t)**2) else 'two'
def orient(A,B,C):
    # Determinant of homogeneous point rows, independent of vector subtraction.
    return A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1])
def cross4(A,B,C,D):
    if orient(A,B,C)*orient(A,B,D)>=0: return False
    return orient(C,D,A)*orient(C,D,B)<0
def oracle(row,points):
    g,r,s,t,c,w=map(F,row)
    A=(0,0); B=(r*c,r*w); D=(g,0)
    R2=g*g+r*r-2*g*r*c
    ell=None; k=None
    if R2:
        k=str(F(R2+s*s-t*t,2*R2))
        ell=str(F(((s+t)**2-R2)*(R2-(s-t)**2),4*R2*R2))
    Z=[]
    for u,v in points:
        C=F(u),F(v)
        ck((C[0]-B[0])**2+(C[1]-B[1])**2==s*s,'left circle')
        ck((C[0]-D[0])**2+C[1]*C[1]==t*t,'right circle')
        d=orient(B,D,C)
        Z.append(dict(C=[u,v],side=int(d>0)-int(d<0),block_det=str(4*d),
               proper_crossing=cross4(A,B,C,D) or cross4(B,C,D,A)))
    return dict(B=list(map(str,B)),D=list(map(str,D)),R2=str(R2),k=k,ell2=ell,
               solutions=Z,kind=kind(s,t,R2))
def validate(z):
    ck(set(z)=={'schema','scope','cases','angular','invalid','grid','fixed_input_jump'} and
       z['schema']=='Z062.paper.v1' and z['scope']=='synthetic-plane-only','schema')
    ck(set(z['cases'])==set(cards) and z['invalid']==3,'cases and rejected inputs')
    for name,(row,points) in cards.items():
        expected=oracle(row,points)
        ck(z['cases'][name]==expected,name+' circle / side')
    ck([k['side'] for k in z['cases']['oblique']['solutions']]==[1,-1] and
       all(F(k['C'][1])>0 and not k['proper_crossing'] for k in z['cases']['oblique']['solutions']),'side != crossing')
    ck(z['angular']=={'cos_min':'-5/27','range_R2':['36','144'],'cards':{
       '-1/5':dict(R2='504/5',kind='none'),'-5/27':dict(R2='100',kind='tangent'),
       '0':dict(R2='90',kind='two'),'1':dict(R2='36',kind='two')}},'angle cut')
    ck(z['fixed_input_jump']=={'ordered_sides':[1,-1],'distance_squared':'64','continuity':'not-supported'},'fixed jump')
    allcodes=[]
    for g,r,s,t,(c,w) in product(range(1,7),range(1,7),range(1,7),range(1,7),
          ((1,0),(-1,0),(0,1),(0,-1),(F(3,5),F(4,5)),(F(3,5),F(-4,5)),
           (F(-3,5),F(4,5)),(F(-3,5),F(-4,5)))):
        code=('none','tangent','two','coincident').index(kind(s,t,g*g+r*r-2*g*r*c))
        allcodes.append(code)
    ck(z['grid']==[len(allcodes),sum(x!=0 for x in allcodes),hashlib.sha256(bytes(allcodes)).hexdigest()]
       and len(allcodes)==10368,'independent status sequence')
    print('OK: 11 loop cards, 4 angular edge cards, 10368 independently classified configurations')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
