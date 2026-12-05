from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
S=(F(3,5),F(4,5))
N=(-S[1],S[0])
def dot(x,y): return sum(a*b for a,b in zip(x,y))
def clamp(x,b): return min(b,max(-b,x))
def pack(v): return [str(k) for k in v]
def apply(u,v,s,e):
    a,b=s; n=(-b,a)
    return tuple(u*x+e*v*y for x,y in zip(s,n))
def eval_case(s,e,w,b):
    n=(-s[1],s[0])
    alpha,beta=dot(s,w),dot(n,w)
    bounded=(clamp(alpha,b),clamp(beta,e*b))
    opt=(bounded[0],bounded[1]/e if e else F(0))
    Y=apply(*opt,s,e)
    delta=tuple(i-j for i,j in zip(w,Y))
    if e:
        raw=pack((alpha,beta/e))
    else:
        raw=None
    reason='exact' if not any(delta) else ('structural' if not e and beta else 'budget')
    return dict(target=pack(w),components=pack((alpha,beta)),rank=2 if e else 1,
                status=reason,unique_unbounded=raw,
                nearest_input=pack(opt),nearest_output=pack(Y),residual=pack(delta),
                square=str(dot(delta,delta)),weak_lost=pack(n) if not e else None,
                dual_weak=pack((F(0),e)))
def fixed():
    cards={}
    for e in (F(1),F(1,2),F(1,8),F(0)):
        cards['weak_'+str(e)]=eval_case(S,e,apply(F(0),F(1,2),S,F(1)),F(1))
    cards['strong_0']=eval_case(S,F(0),S,F(1))
    cards['mixed']=eval_case(S,F(1,8),apply(F(3,4),F(1,2),S,F(1)),F(1))
    cards['world_x_0']=eval_case(S,F(0),(F(1),F(0)),F(1))
    return cards
def grid():
    st={'exact':0,'structural':1,'budget':2}
    counts=[0,0,0]; seq=hashlib.sha256()
    for (a,b),e,x,y,k in product(((1,0),S,(-S[1],S[0]),(-1,0)),
         (F(0),F(1,8),F(1,2),F(1),F(2)),
         (F(-1),F(-1,2),F(0),F(1,2),F(1)),
         (F(-1),F(-1,2),F(0),F(1,2),F(1)),(F(1,2),F(1))):
        z=eval_case((a,b),e,(x,y),k)
        i=st[z['status']]
        counts[i]+=1
        seq.update(f"{i};{z['square']}\n".encode('ascii'))
    return [counts,seq.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    out={'schema':'Z065.paper.v1','scope':'synthetic-local-only','cards':fixed(),
        'determinant_pair':{'det':['1/100','1/100'],'weak_gain':['1/100','1/10']},
        'input_budgets':{'required':['3/4','1'],'box':True,'ball':False,'norm2':'25/16',
                         'l1_required':['3/4','1/2'],'l1':False},
        'second_order':{'tangent':['0','1'],'q_half_point':['7/4','1/2'],'q_half_dx':'-1/4',
                        'q_quarter_dx':'-1/16','full_vs_half_dx_ratio':'4'},
        'grid':grid()}
    dst=Path(sys.argv[1]); dst.mkdir()
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
