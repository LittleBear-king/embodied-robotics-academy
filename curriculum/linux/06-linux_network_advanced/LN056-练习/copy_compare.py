"""Synthetic cards and retention counts; no interfaces or real memory mapping."""
from itertools import product

PLAN=(('a',0,5,3),('b',2,3,3)) # name, logical arrival, units, hold span
MODES=('copy','shared')

def trace(plan, mode, source_cap, target_cap, end):
    source={}
    target={}
    seen=[]
    dropped=[]
    charged=src_peak=dst_peak=0
    rows=[]
    for tick in range(end+1):
        source={k:v for k,v in source.items() if v>tick}
        target={k:v for k,v in target.items() if v>tick}
        for name,t,n,span in plan:
            if t!=tick: continue
            if len(source)==source_cap:
                dropped.append((name,'SOURCE'))
                continue
            if mode=='copy' and len(target)==target_cap:
                dropped.append((name,'TARGET'))
                continue
            source[name]=tick+(1 if mode=='copy' else span)
            if mode=='copy':
                target[name]=tick+span
                charged+=n
            seen.append((name,n,tick+span))
        src_peak=max(src_peak,len(source))
        dst_peak=max(dst_peak,len(target))
        rows.append((len(source),len(target)))
    complete=tuple(name for name,n,due in seen if due<=end)
    return (tuple(name for name,n,due in seen),tuple(dropped),complete,charged,
            (src_peak,dst_peak),tuple(rows))

def reference(plan,mode,sc,tc,end):
    granted=[]
    denied=[]
    for key,t,n,s in plan:
        if t>end: continue
        a=sum(begin<=t<ss for _,begin,_,ss,_ in granted)
        b=sum(begin<=t<tt for _,begin,_,_,tt in granted) if mode=='copy' else 0
        if a>=sc: denied.append((key,'SOURCE'))
        elif mode=='copy' and b>=tc: denied.append((key,'TARGET'))
        else: granted.append((key,t,n,t+(1 if mode=='copy' else s),t+s))
    grid=tuple((sum(t<=k<x for _,t,_,x,_ in granted),
                sum(t<=k<y for _,t,_,_,y in granted) if mode=='copy' else 0)
               for k in range(end+1))
    return (tuple(r[0] for r in granted),tuple(denied),
            tuple(r[0] for r in granted if r[4]<=end),
            sum(r[2] for r in granted) if mode=='copy' else 0,
            tuple(map(max,zip(*grid))),grid)

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    copy=trace(PLAN,'copy',2,2,5)
    shared=trace(PLAN,'shared',2,2,5)
    fixed=[
        ('same tasks',copy[:3],shared[:3]),
        ('copy headline',copy[:5],(('a','b'),(),('a','b'),8,(1,2))),
        ('shared headline',shared[:5],(('a','b'),(),('a','b'),0,(2,0))),
        ('copy thin source',trace(PLAN,'copy',1,2,5)[:5],copy[:5]),
        ('shared thin source',trace(PLAN,'shared',1,2,5)[:5],
         (('a',),(('b','SOURCE'),),('a',),0,(1,0))),
        ('copy thin target',trace(PLAN,'copy',2,1,5)[:5],
         (('a',),(('b','TARGET'),),('a',),5,(1,1))),
        ('early cut',trace(PLAN,'copy',2,2,2)[2],()),
        ('equality releases first',trace((('a',0,5,2),('b',2,3,2)),'shared',1,0,4)[2],('a','b')),
    ]
    for t in fixed: check(*t)
    n=0
    for timing in product(range(3),repeat=3):
        for lengths in product((1,3),repeat=3):
            queue=tuple(sorted(((k,t,2+i,s) for i,(k,t,s) in
                       enumerate(zip('abc',timing,lengths))),key=lambda x:x[1]))
            for mode,sc,tc,h in product(MODES,(1,2),(0,1,2),(2,5)):
                check((queue,mode,sc,tc,h),trace(queue,mode,sc,tc,h),reference(queue,mode,sc,tc,h))
                n+=1
    print('LN056 synthetic copy comparison')
    print(f'fixed={len(fixed)} interval_grid={n}')
    print('same 2 completed; narrow copy cost 8 vs 0; source/target peak 1/2 vs 2/0')
    print('source cap 1: shared denies b SOURCE; target cap 1: copy denies b TARGET')

if __name__=='__main__': main()
