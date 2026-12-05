from pathlib import Path
from fractions import Fraction as F
import json

def toy(commands, N, P, ttl, cap=4):
    if min(N,P,cap)<1 or ttl<0: raise ValueError('contract')
    offered={}
    for t,v,w,d in commands:
        if min(t,d)<0 or t%P or t in offered:
            raise ValueError('outer slot')
        offered[t]=F(v), F(w),d
    pending=[]
    latest=None
    x=y=F(0)
    out=[]
    for t in range(N):
        if t in offered:
            v,w,d=offered[t]
            pending.append((t+d,t,v,w))
        arrivals=[item for item in pending if item[0]==t]
        valid=[item for item in arrivals if t-item[1]<=ttl and (latest is None or item[1]>latest[1])]
        if valid:
            latest=max(valid,key=lambda item:item[1])
        now=latest is not None and 0<=t-latest[1]<=ttl
        if now:
            _,born,v,w=latest
            il,ir=v-w,v+w
            scale=min(F(1),F(cap)/max(abs(il),abs(ir),F(cap)))
            a,b=il*scale,ir*scale
        else:
            born=None
            il=ir=a=b=F(0)
        x,y=(x+a)/2,(y+b)/2
        out.append((t,born,il,ir,a,b,x,y,(x+y)/2,(y-x)/2))
    return out

if __name__=='__main__':
    book=json.loads(Path(__file__).with_name('cases.json').read_text())
    for name,cmd,N,P,T in book:
        print(name)
        for row in toy(cmd,N,P,T):
            print(','.join(str(v) if v is not None else '-' for v in row))
