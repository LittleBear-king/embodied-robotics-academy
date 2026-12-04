"""Paper counters; no BPF, devices, clocks, actual CPUs or interfaces."""
from itertools import product

def window(expected, base, ending, ceilings):
    known=0
    unknown={}
    for k in expected:
        a,b=base.get(k),ending.get(k)
        if a is None or b is None: unknown[k]='MISSING'
        elif a[:2]!=b[:2]: unknown[k]='IDENTITY'
        elif a[2]>=b[2]: unknown[k]='ORDER'
        elif not 0<=b[3]-a[3]<=ceilings[k]: unknown[k]='CONFLICT'
        else: known+=b[3]-a[3]
    high=known+sum(ceilings[k] for k in unknown)
    return known,high,tuple(sorted(unknown.items()))

def replay(events):
    current={'a':0,'b':0}
    recorded={}
    timeline=[0]
    for op,k,value in events:
        if op=='add':
            current[k]+=value
            timeline.append(sum(current.values()))
        else: recorded[k]=current[k]
    return tuple(timeline),sum(recorded.values())

KEYS=('a','b','c')
BASE={'a':('v',1,0,7),'b':('v',1,0,4),'c':('v',1,0,0)}
END={'a':('v',1,5,11),'c':('v',2,5,0)}
LIMIT={'a':6,'b':2,'c':3}

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    complete=dict(END,b=('v',1,5,5),c=('v',1,5,2))
    mixed=replay((('read','a',0),('add','a',2),('add','b',3),('read','b',0)))
    common=replay((('add','a',2),('add','b',3),('read','a',0),('read','b',0)))
    fixed=[
        ('partial',window(KEYS,BASE,END,LIMIT),(4,9,(('b','MISSING'),('c','IDENTITY')))),
        ('good',window(KEYS,BASE,complete,LIMIT),(7,7,())),
        ('same zero not same epoch',window(KEYS,BASE,dict(END,b=('v',1,5,4)),LIMIT),
         (4,7,(('c','IDENTITY'),))),
        ('over bound',window(('a',),BASE,dict(END,a=('v',1,5,14)),LIMIT),
         (0,6,(('a','CONFLICT'),))),
        ('wrong order',window(('a',),BASE,dict(END,a=('v',1,0,11)),LIMIT),
         (0,6,(('a','ORDER'),))),
        ('mixed never existed',mixed,((0,2,5),3)),
        ('common view',common,((0,2,5),5)),
    ]
    for t in fixed:check(*t)
    n=0
    for bounds in product(range(3),repeat=3):
        lim=dict(zip(KEYS,bounds))
        for values in product((None,0,1,2),repeat=3):
            start={k:('v',1,0,5) for k in KEYS}
            end={k:('v',1,1,5+v) for k,v in zip(KEYS,values) if v is not None}
            domains=[]
            flags=[]
            for k,v,limit in zip(KEYS,values,bounds):
                if v is None or v>limit:
                    domains.append(range(limit+1))
                    flags.append((k,'MISSING' if v is None else 'CONFLICT'))
                else: domains.append((v,))
            possible=[sum(w) for w in product(*domains)]
            check((bounds,values),window(KEYS,start,end,lim),
                  (min(possible),max(possible),tuple(flags)))
            n+=1
    print('LN063 synthetic shard ledger')
    print(f'fixed={len(fixed)} completion_grid={n}')
    print('local capacity bounds: complete [7,7]; one missing and one new epoch => [4,9]')
    print('mixed read total 3 never occurs in true prefix totals 0,2,5')

if __name__=='__main__': main()
