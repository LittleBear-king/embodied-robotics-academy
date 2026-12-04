"""Static instruction cards; no sockets, real data, kernel objects, or clocks."""
from collections import Counter
from itertools import product

PLAN={
 'a':('offer','admit','done','reclaim'),
 'b':('offer','deny'),
 'c':(),
 'd':('offer','admit'),
 'e':('offer','admit','done'),
 'f':('offer','admit','abort','reclaim'),
 'g':('offer','admit','done','reclaim'),
 'h':('offer','admit','done','reclaim'),
}
PROOF={'a':(2,'YES'),'f':(2,'NO'),'g':(1,'YES'),'e':(2,'YES')}
GOAL=2
EDGES={('PLAN','offer'):'OFFERED',('OFFERED','deny'):'DENIED',
       ('OFFERED','admit'):'HELD',('HELD','done'):'DONE',
       ('HELD','abort'):'ABORT',('DONE','reclaim'):'DONE_FREE',
       ('ABORT','reclaim'):'ABORT_FREE'}

def state(events):
    s='PLAN'
    for e in events:
        x=EDGES.get((s,e))
        if x is None: return 'CONFLICT'
        s=x
    return s

def outcome(key,proof):
    if key not in proof: return 'UNKNOWN'
    epoch,v=proof[key]
    if epoch!=GOAL: return 'STALE'
    return v

def audit(ids, rows, proof):
    keys=[k for k,_ in rows]
    if Counter(keys)!=Counter(ids) or len(keys)!=len(set(keys)): return 'COVERAGE'
    return dict(Counter((state(ev),outcome(k,proof)) for k,ev in rows))

# Independent terminal projection of complete legal word prefixes.
WORDS={(): 'PLAN', ('offer',):'OFFERED',('offer','deny'):'DENIED',
       ('offer','admit'):'HELD',('offer','admit','done'):'DONE',
       ('offer','admit','abort'):'ABORT',('offer','admit','done','reclaim'):'DONE_FREE',
       ('offer','admit','abort','reclaim'):'ABORT_FREE'}

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    ids=tuple(PLAN)
    rows=tuple(PLAN.items())
    base=audit(ids,rows,PROOF)
    expected={('DONE_FREE','YES'):1,('DENIED','UNKNOWN'):1,('PLAN','UNKNOWN'):1,
              ('HELD','UNKNOWN'):1,('DONE','YES'):1,('ABORT_FREE','NO'):1,
              ('DONE_FREE','STALE'):1,('DONE_FREE','UNKNOWN'):1}
    changed=dict(PROOF,a=(2,'NO'))
    z=audit(ids,rows,changed)
    def count(tbl,levels):
        return sum(n for (s,v),n in tbl.items() if (s in levels))
    fixed=[
       ('base',base,expected),('reverse',audit(ids,rows[::-1],PROOF),expected),
       ('missing',audit(ids,rows[1:],PROOF),'COVERAGE'),
       ('duplicate',audit(ids,rows[:-1]+rows[:1],PROOF),'COVERAGE'),
       ('funds', (count(base,{'DONE_FREE','ABORT_FREE'}),count(z,{'DONE_FREE','ABORT_FREE'})),(4,4)),
       ('business',(sum(n for (s,v),n in base.items() if v=='YES'),
                    sum(n for (s,v),n in z.items() if v=='YES')),(2,1)),
       ('early reclaim',state(('offer','admit','reclaim')),'CONFLICT'),
       ('replayed reclaim',state(PLAN['a']+('reclaim',)),'CONFLICT'),
       ('stale success',outcome('g',PROOF),'STALE'),
    ]
    for t in fixed: check(*t)
    n=0
    for k in range(6):
        for ev in product(('offer','admit','deny','done','abort','reclaim'),repeat=k):
            check(ev,state(ev),WORDS.get(ev,'CONFLICT'));n+=1
    print('LN059 synthetic loss and reclaim')
    print(f'fixed={len(fixed)} lifecycle_grid={n}')
    print('planned=8, offered=7, admitted=6, local reclaims=4, not reclaimed=2 of admitted')
    print('same local reclaims 4; business confirmations 2 vs 1: unchanged state ledger')
    print('one row missing => COVERAGE; in-row missing => UNKNOWN; old success => STALE')

if __name__=='__main__': main()
