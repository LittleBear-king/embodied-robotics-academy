from fractions import Fraction as F
from pathlib import Path
import json

def sign(x):return (x>0)-(x<0)

def transition(x,u,S,C):
    x,u,S,C=map(F,(x,u,S,C))
    if not S>C>=0:raise ValueError('friction order')
    if not x:
        return (F(0),'stuck') if abs(u)<=S else (u-sign(u)*C,'launch')
    p=x+u-sign(x)*C
    return (p,'moving') if p*x>0 else (F(0),'stopped')

def replay(reference,N,strategy,*,S=2,C=1):
    r,S,C=map(F,(reference,S,C))
    if strategy not in ('pi','moving_ff','start_guard') or N<0:raise ValueError('contract')
    x=I=F(0)
    for k in range(N):
        e=r-x
        f=F(0)
        if r and strategy=='moving_ff': f=sign(r)*C
        if r and strategy=='start_guard': f=sign(r)*(S+F(1,4) if not x else C)
        u=e/2+I+f
        y,mode=transition(x,u,S,C)
        yield k,x,I,u,y,mode
        x,I=y,I+e/2

def interval(rows,group,branch):
    lo=[]; hi=[]
    if type(branch) is not int or branch not in (-1,1):raise ValueError('signed branch')
    for g,s,start,u,moved,covered in rows:
        if type(moved) is not bool or type(covered) is not bool:raise ValueError('observation flags')
        if g!=group or s!=branch or start!='rest' or not covered:continue
        v=F(u)*s
        if v<0: raise ValueError('direction inconsistent')
        (hi if moved else lo).append(v)
    if not lo or not hi:return 'unresolved',None
    low,high=max(lo),min(hi)
    return ('bracket',(low,high)) if low<high else ('conflict',None)

if __name__=='__main__':
    b=json.loads(Path(__file__).with_name('cases.json').read_text())
    print('bracket',interval(b['cards'],'A',1),interval(b['cards'],'B',1))
    for method in ('pi','moving_ff','start_guard'):
        print(method)
        for row in replay(b['reference'],b['N'],method):print(','.join(map(str,row)))
