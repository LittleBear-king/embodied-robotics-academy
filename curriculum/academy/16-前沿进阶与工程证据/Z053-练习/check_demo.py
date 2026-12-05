from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json,sys

cards = {
'A': ([0,1,2,3,3],(0,0,0,0),(0,0,0,0),None,(23,0,3,0),20),
'B': ([0]*5,(0,0,0,0),(0,1,0,0),None,(3,3,1,1),0),
'C': ([0,2,0],(0,0),(0,0),1,(4,1,5,1),-1),
'D': ([0]*4,(1,1,0),(0,0,0),None,(0,0,2,2),0),
}
modes=('00','10','01','11')
def check(ok, label):
    if not ok:
        raise SystemExit('reject: '+label)
def threshold(q,L):
    return q if L is None or abs(q)<=L else (L if q>0 else -L)
def verify(obj):
    check(set(obj)=={'schema','cases','grid','columns'} and obj.get('schema')=='Z053.paper.v1','schema')
    check(obj['columns']==['k','r','r_next','x','y','ff','fb','q','u','d','x_next','e_next','cut_gap'],'columns')
    check(set(obj['cases'])==set(cards),'cases')
    for name,(goal,ns,ds,L,scores,inter) in cards.items():
        c=obj['cases'][name]
        check(set(c)=={'runs','front','back','interaction','total'} and set(c['runs'])==set(modes),name+' fields')
        for ident,j in zip(modes,scores):
            f,b=map(int,ident)
            err=0
            es, xs, rr=[],[0],[]
            for idx,(p,n,d) in enumerate(zip((s-t for t,s in zip(goal,goal[1:])),ns,ds)):
                x=goal[idx]-err
                a,z=f*p,b*(err-n)
                u=threshold(a+z,L)
                prev=err
                err=prev+p-u-d
                nxt=goal[idx+1]-err
                rr.append([idx,goal[idx],goal[idx+1],x,x+n,a,z,a+z,u,d,nxt,err,a+z-u])
                xs.append(nxt)
                es.append(err)
            result={'x':xs,'e':es,'rows':rr,'sse':j,'peak':max(map(abs,es)),
                    'cuts':sum(abs(row[7])>L for row in rr) if L is not None else 0,
                    'final':es[-1],'iae':sum(map(abs,es))}
            check(sum(e**2 for e in es)==j,name+' hand score')
            check(c['runs'][ident]==result,name+' / '+ident)
        a,u,v,w=scores
        check(c['front']==[a-u,v-w] and c['back']==[a-v,u-w]
              and c['interaction']==inter==(a-v)-(u-w) and c['total']==a-w,name+' metrics')
    check(obj['grid']==5*5*3*3*2*2*4*4,'grid size')
    comparisons=0
    for e,p,n,d,f,b,k,L in product(range(-2,3),range(-2,3),range(-1,2),range(-1,2),
                                    (0,1),(0,1),(0,Q(1,2),1,2),(None,0,1,2)):
        ff = f*p
        feedback=b*k*(e-n)
        u=threshold(ff+feedback,L)
        err=e+p-u-d
        gap=ff+feedback-u
        check(err==(1-b*k)*e+(1-f)*p+b*k*n-d+gap,'independent expanded recurrence')
        for shift in (-11,21):
            moved=shift-e+u+d
            check(shift+p-moved==err,'translation invariance')
        comparisons+=1
    print(f'OK: 16 hand cards, all step rows, {comparisons} identities + {2*comparisons} translations')

if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: check_demo.py REPORT')
    verify(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')))
