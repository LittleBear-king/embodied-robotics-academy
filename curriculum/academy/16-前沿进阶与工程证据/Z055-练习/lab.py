from fractions import Fraction as F
from itertools import product
from pathlib import Path
import json,sys

U=[3,3,3,-2,-2,-2]
cards={'A': (0,list(range(1,7)),U,2,1),
       'B': (0,list(range(1,7)),U,1,2),
       'C': (0,[F(1,2),F(3,2),2,3],[2,2,-2,-2],2,1),
       'M': (0,list(range(1,7)),[-x for x in U],1,2)}
joint_cards={'overlap':(2,-3,1,1,1,-2,2), 'conflict':(3,-3,1,F(1,2),1,-2,2),
             'point':(3,4,1,1,1,-2,2)}
def clamp(z,lo,hi): return max(lo,min(hi,z))
def step(y,q,up,down,dt):
    if dt<=0 or min(up,down)<0: raise ValueError('invalid interval or rate')
    delta=q-y
    lo,hi=-down*dt,up*dt
    return y+clamp(delta,lo,hi), 'rise' if delta>hi else ('fall' if delta<lo else 'track')
def row(y,q,up,down,dt):
    n,kind=step(y,q,up,down,dt)
    return [*map(str,(dt,y,q,y-down*dt,y+up*dt,n,n-y,abs(q-n))),kind]
def run(card):
    y,ts,qs,up,down=card
    prev=0
    rows=[]
    for t,q in zip(ts,qs):
        r=row(y,q,up,down,t-prev)
        rows.append([str(t)]+r)
        y=F(r[5])
        prev=t
    return rows
def combined(c):
    y,q,up,down,dt,mn,mx=c
    lo,hi=y-down*dt,y+up*dt
    left,right=max(mn,lo),min(mx,hi)
    got=clamp(q,left,right) if left<=right else None
    af=clamp(clamp(q,mn,mx),lo,hi)
    rf=clamp(clamp(q,lo,hi),mn,mx)
    return {'rate':list(map(str,(lo,hi))),'joint':list(map(str,(left,right))) if got is not None else None,
            'value':str(got) if got is not None else None,'amplitude_first':str(af),'rate_first':str(rf)}
def grid():
    count=0
    for y,q,a,b,h in product(range(-3,4),range(-3,4),(0,F(1,2),1,2),(0,F(1,2),1,2),(F(1,2),1,2)):
        x,s=step(y,q,a,b,h)
        m,z=step(-y,-q,b,a,h)
        if m!=-x or z!={'rise':'fall','fall':'rise','track':'track'}[s]: raise ValueError('mirror')
        if step(step(y,q,a,b,F(h,2))[0],q,a,b,F(h,2))[0]!=x: raise ValueError('split')
        count+=1
    return count
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1])
    summary={}
    for key in ('A','B'):
        rows=run(cards[key])
        xs=[F(r[6]) for r in rows]
        ds=[F(r[8]) for r in rows]
        first=lambda span,test: next((i+1 for i in span if test(xs[i])),None)
        summary[key]={'up_target':first(range(3),lambda x:x==3),
                      'nonpositive':first(range(3,6),lambda x:x<=0),
                      'strict_negative':first(range(3,6),lambda x:x<0),
                      'down_target':first(range(3,6),lambda x:x==-2),
                      'early_abs':str(sum(ds[:3])),'late_abs':str(sum(ds[3:])),
                      'square':str(sum(d*d for d in ds))}
    invalid=0
    for a,b,h in ((1,1,0),(1,1,-1),(-1,1,1),(1,-1,1)):
        try: step(0,0,a,b,h)
        except ValueError: invalid+=1
    out={'schema':'Z055.paper.v1','columns':'t dt old q lo hi applied delta abs_gap branch'.split(),
         'cards':{k:run(v) for k,v in cards.items()},'joint':{k:combined(v) for k,v in joint_cards.items()},
         'summary':summary,'grid':grid(),'invalid':invalid}
    dst.mkdir()
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
