from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
def ck(ok,key):
    if not ok: raise SystemExit('reject: '+key)
def oracle(O,P,V):
    x,y=P[0]-O[0],P[1]-O[1]
    u,v=V
    tau=(-y)*u+x*v
    norm=u*u+v*v
    d2=None
    if norm:
        k=F(x*u+y*v,norm)
        qx,qy=x-k*u,y-k*v
        ck(qx*u+qy*v==0,'foot perpendicular')
        d2=str(qx*qx+qy*qy)
    return dict(torque=str(tau),norm2=str(norm),arm2=d2,
                signed_side=(int(tau>0)-int(tau<0)) if norm else None)
def validate(o):
    ck(set(o)=={'schema','scope','poses','fixed','grid'} and o['schema']=='Z064.paper.v1'
        and o['scope']=='synthetic-moment-only','schema')
    pts=((5,0),(3,4),(0,5),(-3,4),(-5,0))
    wanted={'down':(-20,-12,0,12,20),'right':(0,-16,-20,-16,0),
            'tangent':(20,)*5,'radial':(0,)*5}
    forces={
       'down':[(0,-4)]*5,'right':[(4,0)]*5,
       'tangent':[(0,4),(F(-16,5),F(12,5)),(-4,0),(F(-16,5),F(-12,5)),(0,-4)],
       'radial':[(4,0),(F(12,5),F(16,5)),(0,4),(F(-12,5),F(16,5)),(-4,0)]}
    ck(set(o['poses'])==set(wanted),'pose set')
    for k in wanted:
        out=[oracle((0,0),p,v) for p,v in zip(pts,forces[k])]
        ck(out==o['poses'][k] and tuple(int(w['torque']) for w in out)==wanted[k],k+' moment')
    P=(3,4); D=(0,-4); F0=(3,-4)
    def f(O,P,V): return oracle(O,P,V)
    fixed={'oblique':f((0,0),P,F0),'foot':['96/25','72/25'],
       'shared_line':f((0,0),(6,0),F0),'zero':f((0,0),P,(0,0)),
       'old_origin':f((0,0),P,D),'new_origin':f((2,0),P,D),'along_origin':f((0,2),P,D),
       'rotated':f((0,0),(-4,3),(4,0)), 'same_line_diff_radius':['25','36'],
       'couple':{'net':['0','0'],'torque':'4','shifted':'4'},
       'range':{'world_right_half_end':['0','0'],'world_right_half_all':['-20','0'],
                'paired':['-15','-15'],'unpaired_outer':['-25','-9']}}
    ck(o['fixed']==fixed,'fixed line / shifts / couple / intervals')
    cx,cy=map(F,o['fixed']['foot'])
    ck(3*cx-4*cy==0 and cx*cx+cy*cy==F(24,5)**2,'foot independent witness')
    ck(sum(F(f((2,0),p,v)['torque']) for p,v in (((1,0),(0,2)),((-1,0),(0,-2))))==4,'couple shift')
    count=0; pieces=[]
    Oset=list(product(range(-2,3),repeat=2))
    for O,P,V in product(Oset,Oset,((0,0),(1,0),(0,-1),(2,1),(-3,4),(3,-4))):
        a=oracle(O,P,V)
        norm=F(a['norm2'])
        if norm:
            ck(F(a['arm2'])*norm==F(a['torque'])**2,'perpendicular identity')
        else:
            ck(a['arm2'] is None and a['signed_side'] is None,'zero force undefined')
        pieces.append(f"{a['torque']};{a['arm2']}\n")
        count+=1
    ck(o['grid']==[count,hashlib.sha256(''.join(pieces).encode('ascii')).hexdigest()]
       and count==3750,'per-case sequence')
    print('OK: 20 pose/force cards, exact foot/shift/couple cards, 3750 independent tangent/projection checks')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: check_demo.py REPORT')
    validate(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
