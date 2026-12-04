"""Pure classroom ownership tokens; no AF_XDP, I/O or clock."""
from itertools import product

STATES=('AVAILABLE','READY','TX','BUSY','CQ')
OPS=('prepare','submit','take','complete','reap')
EDGES=dict(zip(OPS,zip(STATES,STATES[1:]+STATES[:1])))
PLAN=(('prepare',0,1),('submit',0,1),('take',0,1),
      ('prepare',1,1),('submit',1,1),('take',1,1),
      ('prepare',0,2),('complete',0,1),('complete',1,1),
      ('reap',0,1),('complete',1,1),('reap',1,1),
      ('prepare',0,2),('submit',0,2),('take',0,2),
      ('complete',0,1),('complete',0,2),('reap',0,2))

def replay(events,size=2):
    states=[('AVAILABLE',0)]*size
    trace=[tuple(states)]; bad=[]
    for i,(op,k,g) in enumerate(events):
        move=EDGES.get(op)
        ok=False
        if move and 0<=k<size:
            state,gen=states[k]
            src,dst=move
            ok=(src==state and g==gen+(op=='prepare')
                and (dst not in ('TX','CQ') or all(s!=dst for s,_ in states)))
            if ok: states[k]=(dst,g)
        if not ok: bad.append(i)
        trace.append(tuple(states))
    return tuple(trace),tuple(bad)

def independent(events,size=2):
    # Positions of tokens along a five-place circle; per-slot lap advances at entrance.
    at=[0]*size
    laps=[0]*size
    trace=[tuple(zip((STATES[j] for j in at),laps))]
    refused=[]
    for i,(op,key,g) in enumerate(events):
        options={(OPS[p],k,laps[k]+(p==0))
                 for k,p in enumerate(at)
                 if ((p+1)%5 not in (2,4) or (p+1)%5 not in at)}
        if (op,key,g) in options:
            at[key]=(at[key]+1)%5
            laps[key]=g
        else: refused.append(i)
        trace.append(tuple(zip((STATES[j] for j in at),laps)))
    return tuple(trace),tuple(refused)

def summary(events, business):
    h,bad=replay(events)
    finished={(k,g) for i,(op,k,g) in enumerate(events) if op=='reap' and i not in bad}
    proved={id for id,st in business.items() if st=='YES'}
    return h,bad,len(finished),len(finished & proved)

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    h,bad=replay(PLAN)
    a=summary(PLAN,{(0,1):'YES',(1,1):'NO'})
    b=summary(PLAN,{(0,1):'NO',(1,1):'NO'})
    cases=[
       ('rejected',bad,(6,8,15)),('tx-empty-work',h[6],(('BUSY',1),('BUSY',1))),
       ('cq-pending',h[8],(('CQ',1),('BUSY',1))),
       ('cq-full',h[9],h[8]),('first-reap',h[10],(('AVAILABLE',1),('BUSY',1))),
       ('old-generation',h[16],h[15]),('end',h[-1],(('AVAILABLE',2),('AVAILABLE',1))),
       ('two-slices',a[:3],b[:3]),('business contrast',(a[-2:],b[-2:]),((3,1),(3,0))),
       ('ref',replay(PLAN),independent(PLAN)),('bad index',replay((('prepare',-1,1),))[1],(0,)),
    ]
    for case in cases: check(*case)
    n=0
    for seq in product(tuple(product(OPS,(0,1),(1,2))),repeat=4):
        check(seq,replay(seq),independent(seq)); n+=1
    print('LN054 synthetic transmission completion')
    print(f'fixed={len(cases)} four_event_grid={n}')
    print('TX empty can coexist with 2 BUSY; CQ full preserves BUSY in this model')
    print('rejected indices 6,8,15; same local reaps 3, independent business confirmations 1 vs 0')

if __name__=='__main__': main()
