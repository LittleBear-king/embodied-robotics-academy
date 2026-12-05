from fractions import Fraction as F
from pathlib import Path
import json

def report(plan,obs,asof):
    asof=F(asof)
    pp={}
    for k,r,d in plan:
        r,d=F(r),F(d)
        if k in pp or r>d:raise ValueError('schedule')
        pp[k]=(r,d)
    oo={}
    for k,kind,t in obs:
        t=F(t)
        if k not in pp or k in oo or kind not in ('completion','drop','open'):
            raise ValueError('observation identity')
        if not pp[k][0]<=t<=asof:raise ValueError('observation time')
        oo[k]=(kind,t)
    bars=[]
    lat=[]
    good=bad=unknown=due=0
    for k,(r,d) in pp.items():
        if r>asof:
            bars.append((k,'.'))
            continue
        kind,t=oo.get(k,(None,None))
        if kind=='completion':
            st='H' if t<=d else 'L'
            lat.append(t-r)
        elif kind=='drop':st='D'
        elif d>asof:st='P'
        elif kind=='open' and t>=d:st='O'
        else:st='?'
        bars.append((k,st))
        if d<=asof:
            due+=1
            if st=='H':good+=1
            elif st in ('L','D','O'):bad+=1
            else:unknown+=1
    mean=sum(lat,F(0))/len(lat) if lat else None
    limits=(F(good,due),F(good+unknown,due)) if due else None
    return bars,mean,(due,good,bad,unknown),limits

if __name__=='__main__':
    book=json.loads(Path(__file__).with_name('cases.json').read_text())
    for name,c in book.items():
        bars,mean,count,lim=report(*c)
        print(name,'|'.join(st for _,st in bars),'mean=',mean,'due hit miss unknown=',count,'hit_bounds=',lim)
