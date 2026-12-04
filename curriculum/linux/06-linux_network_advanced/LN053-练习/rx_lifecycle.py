"""In-memory classroom tokens only, not an AF_XDP client."""
from itertools import product

STATES=('FREE','FILL','WORK','RX','HELD')
RULE={'offer':('FREE','FILL'),'reserve':('FILL','WORK'),
      'publish':('WORK','RX'),'take':('RX','HELD'),'return':('HELD','FREE')}
PLAN=(
 ('offer',0),('offer',1),('reserve',0),('offer',1),('reserve',1),
 ('publish',0),('publish',1),('return',0),('take',0),
 ('publish',1),('return',0),('take',1),('return',1),
)

def replay(events,size=2):
    cells=['FREE']*size
    trace=[tuple(cells)]
    bad=[]
    for i,(op,key) in enumerate(events):
        step=RULE.get(op)
        if (step is None or not 0<=key<size or cells[key]!=step[0]
                or (step[1] in ('FILL','RX') and step[1] in cells)):
            bad.append(i)
        else:
            cells[key]=step[1]
        trace.append(tuple(cells))
    return tuple(trace),tuple(bad)

def oracle(events,size=2):
    free=set(range(size))
    fill=set()
    work=set()
    rx=set()
    held=set()
    groups=(free,fill,work,rx,held)
    moves={'offer':(free,fill,1),'reserve':(fill,work,size),
           'publish':(work,rx,1),'take':(rx,held,size),'return':(held,free,size)}
    history=[('FREE',)*size]
    bad=[]
    for i,(op,key) in enumerate(events):
        source,dest,cap=moves.get(op,((),(),0))
        if key in source and len(dest)<cap:
            source.remove(key)
            dest.add(key)
        else:
            bad.append(i)
        cells={key:tag for tag,group in zip(STATES,groups) for key in group}
        if sum(map(len,groups))!=size or set(cells)!=set(range(size)):
            raise SystemExit('membership conservation failed')
        history.append(tuple(cells[key] for key in range(size)))
    return tuple(history),tuple(bad)

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    s,bad=replay(PLAN)
    fixed=[
      ('rejects',bad,(1,6,7)),
      ('reserve-hidden',s[3],('WORK','FREE')),
      ('empty-fill-but-both-held',s[5],('WORK','WORK')),
      ('rx full',s[6],('RX','WORK')),
      ('full retry holds',s[7],s[6]),
      ('return-before-take',s[8],s[7]),
      ('after take',s[9],('HELD','WORK')),
      ('after retry',s[10],('HELD','RX')),
      ('end',s[-1],('FREE','FREE')),
      ('end-alone-insufficient',replay(())[0][-1],s[-1]),
      ('fixed-oracle',replay(PLAN),oracle(PLAN)),
      ('wrong-id',replay((('offer',-1),))[1],(0,)),
    ]
    for t in fixed: check(*t)
    n=0
    for seq in product(tuple(product(RULE,(0,1))),repeat=4):
        check(seq,replay(seq),oracle(seq)); n+=1
    print('LN053 synthetic receive lifecycle')
    print(f'fixed={len(fixed)} four_event_grid={n}')
    print('FILL empty can coexist with two WORK slots and RX empty')
    print('RX full preserves work; acquire precedes reuse; rejected indices 1,6,7')

if __name__=='__main__': main()
