from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def mat(T):
    (c,s),(a,b)=T
    return ((c,-s,a),(s,c,b),(0,0,1))
def mul(A,B):
    return tuple(tuple(sum(a*b for a,b in zip(row,col)) for col in zip(*B)) for row in A)
def apply(H,x):
    return tuple(sum(a*b for a,b in zip(row,x)) for row in H)
def invert(H):
    a,b,p=H[0]; c,d,q=H[1]
    return ((a,c,-a*p-c*q),(b,d,-b*p-d*q),(0,0,1))
def kind(a,b,d):
    if d==0: return 'infinite' if a==b else 'none'
    if d>a+b or d<abs(a-b): return 'none'
    if d in (a+b,abs(a-b)): return 'tangent'
    return 'two'
anchors={
 'main':((5,5,6),'3','16',[['3','4'],['3','-4']]),
 'external':((5,5,10),'5','0',[['5','0']]),
 'outside':((5,5,11),'11/2','-21/4',[]),
 'unequal':((5,4,3),'3','16',[['3','4'],['3','-4']]),
 'internal':((5,3,2),'5','0',[['5','0']]),
 'coincident':((5,5,0),None,None,[]),
 'coincident_unequal':((5,4,0),None,None,[]),
 'radical':((5,5,4),'2','21',[]),
}
def validate(o):
    ck(set(o)=={'schema','scope','frames','circles','tangent','grid'} and
       o['schema']=='Z061.paper.v1' and o['scope']=='synthetic-plane-only','schema')
    A=mat(((0,1),(2,1))); B=mat(((F(3,5),F(4,5)),(3,0)))
    h=mul(A,B); w=(5,0,1)
    z=apply(h,w)
    back=apply(invert(h),z)
    ff={'forward':list(map(str,z[:2])),'inverse':list(map(str,back[:2])),
        'rotation':[str(h[0][0]),str(h[1][0])],'origin':[str(h[0][2]),str(h[1][2])],
        'reverse_order':list(map(str,apply(mul(B,A),w)[:2])),
        'point_join':True,'frame_join':False}
    ck(o['frames']==ff and z==(-2,7,1) and back==w,'composition / pin')
    ck(set(o['circles'])==set(anchors),'circle names')
    for name,((a,b,d),xs,hs,pts) in anchors.items():
        ck(o['circles'][name]==[kind(a,b,d),xs,hs,pts],name+' hand case')
        for px,py in pts:
            x,y=F(px),F(py)
            ck(x**2+y**2==a**2 and (x-d)**2+y**2==b**2,name+' point')
    reg={}
    for y in (4,-4):
        x,d=3,6; u,v=F(1,2),F(-3,2*y)
        residuals=[2*x*u+2*y*v,2*(x-d)*(u-1)+2*y*v]
        left=(x+u)**2+(y+v)**2-25
        right=(x+u-d-1)**2+(y+v)**2-25
        ck(residuals==[0,0] and left==right==F(25,64),'finite vs tangent')
        reg[str(y)]={'dxdy':[str(u),str(v)],'linear':['0','0'],'finite':[str(left),str(right)],
                     'det':str(4*d*y),'full_rank':2,
                     'dirs':[['3/5',str(F(y,5))],['-3/5',str(F(y,5))]]}
    ck(o['tangent']=={'regular':reg,'touch':{'det':'0','full_rank':2,'given_dd_one':'inconsistent'},
                      'coincident_side_rank':2,'coincident_top_rank':1},'rank classes')
    circle=0
    for a,b,d in product(range(1,9),range(1,9),range(17)):
        if d:
            u=F(d*d+a*a-b*b,2*d)
            h=a*a-u*u
            from_sign='two' if h>0 else ('tangent' if h==0 else 'none')
            ck(from_sign==kind(a,b,d),'triangle inequality')
        circle+=1
    transforms=0
    rs=((1,0),(0,1),(-1,0),(0,-1),(F(3,5),F(4,5)),(F(5,13),F(-12,13)))
    pts=((-2,1),(0,0),(4,-3))
    for ra,rb,pa,pb,w in product(rs,rs,pts,pts,pts):
        A,B=mat((ra,pa)),mat((rb,pb))
        H=mul(A,B); X=(*w,1)
        ck(apply(H,X)==apply(A,apply(B,X)) and apply(invert(H),apply(H,X))==X,'homogeneous maps')
        transforms+=1
    ck(o['grid']==[circle,transforms]==[1088,972],'counts')
    print('OK: 8 circle cards, 3 rank geometries, 1088 radius/distance and 972 frame checks')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
