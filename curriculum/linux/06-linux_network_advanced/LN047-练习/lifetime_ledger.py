"""Synthetic handles and counts, no kernel objects, files, or I/O except summary."""
from itertools import product
from typing import NamedTuple

class Stamp(NamedTuple):
    obj: str
    schema: str
    generation: int
    tick: int
    value: int

def delta(first,last):
    if first is None or last is None:
        return 'UNKNOWN'
    if first[:3]!=last[:3]:
        return 'BASELINE'
    if first.tick>=last.tick or first.value<0 or last.value<first.value:
        return 'CONFLICT'
    return last.value-first.value

STEPS=(
    ('bind','writer','m1'), ('bind','reader','m1'), ('bind','alias','m1'),
    ('drop','writer','m1'), ('reuse','writer','m1'), ('drop','alias','m1'),
    ('bind','alias','m2'), ('drop','writer','m1'), ('drop','reader','m1'),
    ('bind','reader','m2'), ('drop','alias','m2'), ('drop','reader','m2'),
)

def lifecycle(events):
    live={}
    dead=set()
    snapshots=[]
    for verb,actor,obj in events:
        if verb in ('bind','reuse'):
            if actor in live or obj in dead or (verb=='reuse' and obj not in live.values()):
                raise ValueError('bind')
            live[actor]=obj
        elif verb=='drop':
            if live.get(actor)!=obj:
                raise ValueError('drop')
            del live[actor]
            if obj not in live.values():
                dead.add(obj)
        else:
            raise ValueError('verb')
        snapshots.append((tuple(sorted(live.values())),tuple(sorted(dead))))
    return tuple(snapshots)

def expect(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    history=lifecycle(STEPS)
    stamp=Stamp('m1','schema-1',1,3,8)
    fixed=[
        ('after-writer-exit',history[3],(('m1','m1'),())),
        ('after-rebind-alias',history[6],(('m1','m1','m2'),())),
        ('after-last-old',history[8],(('m2',),('m1',))),
        ('only-reader-new',history[10],(('m2',),('m1',))),
        ('released',history[-1],((),('m1','m2'))),
        ('reuse-same',delta(stamp,stamp._replace(tick=4,value=10)),2),
        ('equal-continues',delta(stamp,stamp._replace(tick=4)),0),
        ('equal-reset',delta(stamp,stamp._replace(tick=4,generation=2)),'BASELINE'),
        ('equal-replacement',delta(stamp,stamp._replace(tick=4,obj='m2')),'BASELINE'),
        ('schema',delta(stamp,stamp._replace(tick=4,schema='schema-2')),'BASELINE'),
        ('missing',delta(stamp,None),'UNKNOWN'),
        ('decrease',delta(stamp,stamp._replace(tick=4,value=2)),'CONFLICT'),
    ]
    for t in fixed: expect(*t)
    for bad in ((('drop','writer','m1'),),STEPS+(('bind','writer','m1'),)):
        try:
            lifecycle(bad)
        except ValueError:
            pass
        else:
            raise SystemExit('bad lifetime accepted')
    checks=0
    # Independent oracle: reference counts as overlap of paper half-open intervals.
    actors=('alias','writer','reader')
    spans=((0,1),(0,2),(0,3),(1,2),(1,3),(2,3))
    for ends in product(spans, repeat=3):
        cover=set().union(*(set(range(a,b)) for a,b in ends))
        if cover!=set(range(min(cover),max(cover)+1)):
            continue
        ev=sorted((step,edge,actor)
                  for actor,(start,end) in zip(actors,ends)
                  for step,edge in ((start,0),(end,1)))
        result=lifecycle(tuple(('bind' if edge==0 else 'drop',actor,'x')
                               for _,edge,actor in ev))
        locations={(actor,edge):idx for idx,(_,edge,actor) in enumerate(ev)}
        for idx,(values,dead) in enumerate(result):
            count=sum(locations[(a,0)]<=idx<locations[(a,1)] for a in actors)
            expect((ends,idx),(len(values),bool(dead)),(count,count==0))
            checks+=1
    print('LN047 synthetic object lifecycle')
    print(f'fixed={len(fixed)+2} interval_grid={checks}')
    print('alias replacement leaves old reader; new alias does not replace the prior object there')
    print('the same value 8: same identity/epoch => 0; replacement/reset => BASELINE')

if __name__=='__main__': main()
