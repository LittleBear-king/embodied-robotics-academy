"""Synthetic reading slots only. No clocks, threads, models or devices."""
from itertools import product

def must(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def formula(p,q,a,b,d,h,pub_first):
    rows=[]
    for t in range(b,h+1,q):
        right=t-a-d-(0 if pub_first else 1)
        k=right//p
        rows.append((t,None,None) if k<0 else (t,k,t-a-k*p))
    return rows

def events(p,q,a,b,d,h,pub_first):
    pub_rank,read_rank=(0,1) if pub_first else (1,0)
    events=[(s+d,pub_rank,'P',k,s) for k,s in enumerate(range(a,h+1,p)) if s+d<=h]
    events.extend((r,read_rank,'R',None,None) for r in range(b,h+1,q))
    last=None
    out=[]
    for t,_,kind,k,source in sorted(events):
        if kind=='P':
            last=(k,source)
        else:
            out.append((t,None,None) if last is None else (t,last[0],t-last[1]))
    return out

def main():
    x=formula(4,1,0,0,1,15,True)
    y=formula(4,4,0,0,1,15,True)
    z=formula(4,4,0,1,1,15,True)
    must(x[0]==(0,None,None) and x[1]==(1,0,1) and x[4]==(4,0,4),'initial slots')
    must(len(x)==16 and len({r[1] for r in x if r[1] is not None})==4,'unique')
    must(max(r[2] for r in x if r[2] is not None)==4,'max age')
    must(y==[(0,None,None),(4,0,4),(8,1,4),(12,2,4)],'phase 0')
    must(z==[(1,0,1),(5,1,1),(9,2,1),(13,3,1)],'phase 1')
    must(formula(4,4,0,1,1,15,False)==
         [(1,None,None),(5,0,5),(9,1,5),(13,2,5)],'same-slot ordering')
    cases=0
    for p,q,a,b,d,h,rule in product(range(1,7),range(1,7),range(5),range(5),
                                     range(4),range(16),(False,True)):
        args=(p,q,a,b,d,h,rule)
        must(formula(*args)==events(*args),args)
        cases+=1
    must(cases==115200,cases)
    print('fast readers=16, unique source products=4, max age=4')
    print('equal periods: phase 0 age4, phase 1 age1; read-first at tie age5 after initial empty')
    print(f'integer formula vs explicit event order={cases}')

if __name__=='__main__':
    main()
