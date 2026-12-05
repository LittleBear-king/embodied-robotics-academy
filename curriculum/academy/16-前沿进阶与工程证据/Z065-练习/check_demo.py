from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
s=(F(3,5),F(4,5)); n=(F(-4,5),F(3,5))
cards={
 'weak_1':(F(1),(F(-2,5),F(3,10)),(0,F(1,2)),'exact','0'),
 'weak_1/2':(F(1,2),(F(-2,5),F(3,10)),(0,1),'exact','0'),
 'weak_1/8':(F(1,8),(F(-2,5),F(3,10)),(0,1),'budget','9/64'),
 'weak_0':(F(0),(F(-2,5),F(3,10)),(0,0),'structural','1/4'),
 'strong_0':(F(0),s,(1,0),'exact','0'),
 'mixed':(F(1,8),(F(1,20),F(9,10)),(F(3,4),1),'budget','9/64'),
 'world_x_0':(F(0),(F(1),F(0)),(F(3,5),0),'structural','16/25'),
}
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def independent(a,b,e,x,y,k):
    alpha=a*x+b*y
    # Rotate via the cross-product coordinate, not by calling the generator.
    beta=a*y-b*x
    ex=max(0,abs(alpha)-k); ey=max(0,abs(beta)-e*k)
    s2=ex*ex+ey*ey
    stat='exact' if s2==0 else ('structural' if e==0 and beta else 'budget')
    return alpha,beta,s2,stat
def validate(z):
    ck(set(z)=={'schema','scope','cards','determinant_pair','input_budgets','second_order','grid'} and
       z['schema']=='Z065.paper.v1' and z['scope']=='synthetic-local-only','scope')
    ck(set(z['cards'])==set(cards),'card set')
    for key,(e,w,nearest,st,s2) in cards.items():
        alpha,beta,squared,kind=independent(*s,e,*w,1)
        ck(str(squared)==s2 and kind==st,key+' theoretical bound')
        u,v=nearest
        # Forward multiplication in the original world coordinates.
        out=(F(3,5)*u-F(4,5)*e*v,F(4,5)*u+F(3,5)*e*v)
        res=(w[0]-out[0],w[1]-out[1])
        ck(sum(t*t for t in res)==squared and abs(u)<=1 and abs(v)<=1,key+' witness')
        raw=None
        if e:
            a,b,c,d=F(3,5),-F(4,5)*e,F(4,5),F(3,5)*e
            det=a*d-b*c
            raw=list(map(str,((d*w[0]-b*w[1])/det,(-c*w[0]+a*w[1])/det)))
        expected=dict(target=list(map(str,w)),components=list(map(str,(alpha,beta))),
                      rank=2 if e else 1,status=st,unique_unbounded=raw,nearest_input=list(map(str,nearest)),
                      nearest_output=list(map(str,out)),residual=list(map(str,res)),square=s2,
                      weak_lost=None if e else list(map(str,n)),dual_weak=['0',str(e)])
        ck(z['cards'][key]==expected,key+' fields')
    ck(z['determinant_pair']=={'det':['1/100','1/100'],'weak_gain':['1/100','1/10']},'det example')
    ck(z['input_budgets']=={'required':['3/4','1'],'box':True,'ball':False,
                             'norm2':'25/16','l1_required':['3/4','1/2'],'l1':False},'budget types')
    ck(z['second_order']=={'tangent':['0','1'],'q_half_point':['7/4','1/2'],
                             'q_half_dx':'-1/4','q_quarter_dx':'-1/16','full_vs_half_dx_ratio':'4'},'finite step')
    pieces=[]; count=[0,0,0]
    for (a,b),e,x,y,k in product(((1,0),s,(-s[1],s[0]),(-1,0)),
         (F(0),F(1,8),F(1,2),F(1),F(2)),
         (F(-1),F(-1,2),F(0),F(1,2),F(1)),
         (F(-1),F(-1,2),F(0),F(1,2),F(1)),(F(1,2),F(1))):
        alpha,beta,v,st=independent(a,b,e,x,y,k)
        idx=('exact','structural','budget').index(st)
        count[idx]+=1
        pieces.append(f'{idx};{v}\n')
    ck(sum(count)==1000 and z['grid']==[count,hashlib.sha256(''.join(pieces).encode('ascii')).hexdigest()],
       'per-case feasibility sequence')
    print('OK: 7 directional cards, determinant/budget/second-order controls, 1000 rational bounds')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
