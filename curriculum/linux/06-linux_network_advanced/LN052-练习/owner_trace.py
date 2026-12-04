"""A paper-token model, not an AF_XDP client or memory accessor."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Event(NamedTuple):
    op: str
    slot: int
    actor: str
    generation: int
    recipient: str = ''

PLAN=(
    Event('claim',0,'A',1),
    Event('offer',0,'A',1,'B'),
    Event('release',0,'A',1),
    Event('take',0,'A',1),
    Event('take',0,'B',1),
    Event('release',0,'B',1),
    Event('claim',0,'A',2),
    Event('offer',0,'A',2,'B'),
    Event('take',0,'B',1),
    Event('take',0,'B',2),
    Event('release',0,'B',2),
)

def scan(events, size=2):
    owners=[('',0,'') for _ in range(size)]
    history=[tuple(owners)]
    denied=[]
    for idx,e in enumerate(events):
        if 0 <= e.slot < size:
            owner,n,mail=owners[e.slot]
            opposite={'A':'B','B':'A'}.get(e.actor)
            key=e.op
            new=None
            if opposite is not None and (key=='offer' or not e.recipient):
                if key=='claim' and not owner and e.generation==n+1:
                    new=(e.actor,e.generation,'')
                elif key=='offer' and owner==e.actor and n==e.generation and e.recipient==opposite:
                    new=('@',n,e.recipient)
                elif key=='take' and owner=='@' and mail==e.actor and n==e.generation:
                    new=(e.actor,n,'')
                elif key=='release' and owner==e.actor and n==e.generation:
                    new=('',n,'')
            if new is not None:
                owners[e.slot]=new
                history.append(tuple(owners))
                continue
        denied.append(idx)
        history.append(tuple(owners))
    return tuple(history),tuple(denied)

# Separate declarative relation on rights sets, instead of mutable list roles.
NODES={
    frozenset({'pool'}): ('',''),
    frozenset({'owns-A'}): ('A',''),
    frozenset({'owns-B'}): ('B',''),
    frozenset({'to-A'}): ('@','A'),
    frozenset({'to-B'}): ('@','B'),
}
EDGES={}
for a,b in (('A','B'),('B','A')):
    own,to,pool=map(lambda x:frozenset((x,)),('owns-'+a,'to-'+a,'pool'))
    EDGES[(pool,'claim',a,'')]=(own,1)
    EDGES[(own,'release',a,'')]=(pool,0)
    EDGES[(own,'offer',a,b)]=(frozenset(('to-'+b,)),0)
    EDGES[(to,'take',a,'')]=(own,0)

def ref(events):
    rights=frozenset(('pool',))
    gen=0
    result=[(('',0,''),)]
    bad=[]
    for i,e in enumerate(events):
        move=EDGES.get((rights,e.op,e.actor,e.recipient))
        if move and e.generation==gen+move[1]:
            rights,gen=move[0],e.generation
        else:
            bad.append(i)
        a,b=NODES[rights]
        result.append(((a,gen,b),))
    return tuple(result),tuple(bad)

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    h,d=scan(PLAN)
    issue={
        2:('@',1,'B'),3:('@',1,'B'),5:('B',1,''),6:('',1,''),
        7:('A',2,''),8:('@',2,'B'),9:('@',2,'B'),10:('B',2,''),11:('',2,''),
    }
    for i,v in issue.items(): check(i,h[i],(v,('',0,'')))
    check('rejections',d,(2,3,8))
    check('bad key',scan((Event('claim',-1,'A',1),))[1],(0,))
    check('offer-self',scan((PLAN[0],Event('offer',0,'A',1,'A')))[1],(1,))
    acts=[Event(k,0,a,g,b if k=='offer' else '')
          for k,a,g in product(('claim','offer','take','release'),('A','B'),(1,2))
          for b in ('B' if a=='A' else 'A',)]
    grid=0
    for seq in product(acts,repeat=4):
        check(seq,scan(seq,1),ref(seq)); grid+=1
    print('LN052 synthetic frame ownership')
    print(f'fixed={len(issue)+3} four_event_grid={grid}')
    print('same slot and recipient in generations 1 and 2; old receipt rejected in generation 2')
    print('in transit there is no active writer; rejected indices 2,3,8; final pool/free')

if __name__=='__main__': main()
