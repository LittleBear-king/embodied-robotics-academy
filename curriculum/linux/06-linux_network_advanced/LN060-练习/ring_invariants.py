"""Pure paper token states. No live I/O, network, packets, or kernel objects."""
from itertools import product

STATES=('FREE','FILL','RX','APP','TX','CQ')
RINGS=('FILL','RX','TX','CQ')
EDGES={'post':('FREE','FILL'),'rx':('FILL','RX'),
       'take':('RX','APP'),'send':('APP','TX'),
       'done':('TX','CQ'),'reap':('CQ','FREE'),
       'release':('APP','FREE')}
CAP={'FILL':2,'RX':1,'TX':1,'CQ':1}
PLAN=(
 ('post',0),('post',1),('rx',0),('rx',1),('take',0),('rx',1),
 ('send',0),('take',1),('send',1),('done',0),('send',1),('done',1),
 ('reap',0),('done',1),('reap',1),
)
MUT=PLAN[:3]+(('release',0),)+PLAN[3:]

def mainline(events):
    at=['FREE','FREE']
    entries=dict.fromkeys(RINGS,0)
    exits=dict.fromkeys(RINGS,0)
    rows=[]
    for op,key in events:
        src,dst=EDGES[op]
        failure=('OWNER' if src!=at[key] else
                 'FULL' if dst in CAP and at.count(dst)>=CAP[dst] else '')
        if not failure:
            at[key]=dst
            if src in CAP: exits[src]+=1
            if dst in CAP: entries[dst]+=1
        counts=tuple(entries[r]-exits[r] for r in RINGS)
        if counts!=tuple(at.count(r) for r in RINGS):
            raise SystemExit('local conservation')
        rows.append((failure,tuple(at),counts))
    return tuple(rows)

WORDS=('post','rx','take','send','done','reap')
def independent(events):
    by_stage={s:set() for s in STATES}
    by_stage['FREE'].update((0,1))
    rows=[]
    for k,n in events:
        j=WORDS.index(k) if k!='release' else 3
        src=STATES[j]; dst=STATES[(j+1)%6] if k!='release' else 'FREE'
        error=''
        if n not in by_stage[src]:
            error='OWNER'
        elif len(by_stage[dst]) >= CAP.get(dst,2):
            error='FULL'
        else:
            by_stage[src].remove(n)
            by_stage[dst].add(n)
        pairs=[(n,s) for s,v in by_stage.items() for n in v]
        if sorted(n for n,_ in pairs)!=[0,1]:
            raise SystemExit('identity partition')
        rows.append((error,tuple(s for n,s in sorted(pairs)),
                     tuple(len(by_stage[r]) for r in RINGS)))
    return tuple(rows)

def eq(t,a,b):
    if a!=b: raise SystemExit(f'{t}: {a!r} != {b!r}')

def main():
    a=mainline(PLAN); b=mainline(MUT)
    fixed=[
      ('baseline reasons',tuple(i for i,x in enumerate(a) if x[0]),(3,8,11)),
      ('same end',a[-1],b[-1]),
      ('only one extra rejected event',a,b[:3]+b[4:]),('extra wrong owner',b[3][0],'OWNER'),
      ('blocked unchanged',a[2][1:],a[3][1:]),
      ('old frame not already free',b[3][1],('RX','FILL')),
      ('all free',a[-1][1],('FREE','FREE')),
      ('baseline reference',a,independent(PLAN)),
      ('mutated reference',b,independent(MUT)),
      ('release valid',mainline((('post',0),('rx',0),('take',0),('release',0)))[-1],
       ('',('FREE','FREE'),(0,0,0,0))),
    ]
    for t in fixed: eq(*t)
    n=0
    for word in product(tuple(product(EDGES,(0,1))),repeat=4):
        eq(word,mainline(word),independent(word)); n+=1
    print('LN060 synthetic ring invariants')
    print(f'fixed={len(fixed)} sequence_grid={n}')
    print('baseline full at indices 3,8,11; variant adds wrong return while still RX')
    print('same terminal FREE/FREE and empty rings cannot certify prefix validity')

if __name__=='__main__': main()
