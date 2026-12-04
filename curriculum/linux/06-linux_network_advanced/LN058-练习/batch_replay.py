"""Pure Python classroom scheduling cards. No device, clock or network I/O."""
from collections import deque
from itertools import product

PLAN=tuple(zip('abcde',(0,1,3,3,4)))
END=6

def run(items,cap,limit,minimum,end):
    waiting=[]
    served=[]
    refused=[]
    groups=[]
    for t in range(end+1):
        for name,at in items:
            if at==t:
                if len(waiting)<cap: waiting.append((name,at))
                else: refused.append(name)
        if waiting and (len(waiting)>=minimum or t==end):
            picked,waiting=waiting[:limit],waiting[limit:]
            groups.append(tuple(k for k,_ in picked))
            served.extend((k,t-at) for k,at in picked)
    return (tuple(served),tuple(refused),tuple(k for k,_ in waiting),tuple(groups),
            3*len(groups)+len(served))

def reference(items,cap,limit,minimum,end):
    queue=deque()
    waits={name:at for name,at in items}
    grouped={}
    denied=[]
    for step in range(2*(end+1)):
        t,part=divmod(step,2)
        if part==0:
            for name in (k for k,at in items if at==t):
                (denied if len(queue)>=cap else queue).append(name)
        elif not (len(queue)<minimum and t!=end):
            for _ in range(limit):
                if not queue: break
                grouped.setdefault(t,[]).append(queue.popleft())
    services=tuple((name,t-waits[name]) for t,names in grouped.items() for name in names)
    return (services,tuple(denied),tuple(queue),
            tuple(tuple(names) for names in grouped.values()),
            sum(3+len(names) for names in grouped.values()))

def fits(cap,start,total):
    first=min(total,cap-start)
    return (first,total-first)

def check(case,actual,want):
    if actual!=want: raise SystemExit(f'{case}: {actual!r} != {want!r}')

def main():
    one=run(PLAN,3,1,1,END)
    eager=run(PLAN,3,2,1,END)
    wait=run(PLAN,3,2,2,END)
    fixed=[
      ('one',one,((('a',0),('b',0),('c',0),('d',1),('e',1)),(),(),
                  (('a',),('b',),('c',),('d',),('e',)),20)),
      ('eager',eager,((('a',0),('b',0),('c',0),('d',0),('e',0)),(),(),
                      (('a',),('b',),('c','d'),('e',)),17)),
      ('wait',wait,((('a',1),('b',0),('c',0),('d',0),('e',2)),(),(),
                    (('a','b'),('c','d'),('e',)),14)),
      ('thin-capacity',run(PLAN,1,2,1,END)[1],('d',)),
      ('partial-final',run((('a',0),('b',0),('c',0)),3,2,2,0)[2],('c',)),
      ('wrapped',fits(4,3,3),(1,2)),
      ('exact-end',fits(4,2,2),(2,0)),
    ]
    for x in fixed: check(*x)
    n=m=0
    for ts in product(range(4),repeat=3):
        items=tuple(sorted(zip('abc',ts),key=lambda x:x[1]))
        for cap,high,end in product((1,2,3),(1,2,3),(2,4)):
            for low in range(1,high+1):
                args=(items,cap,high,low,end)
                check(args,run(*args),reference(*args));n+=1
    for cap in range(1,9):
        for start,total in product(range(cap),range(cap+1)):
            points=[(start+k)%cap for k in range(total)]
            prefix=next((i for i in range(1,len(points)) if points[i]<points[i-1]),len(points))
            check((cap,start,total),fits(cap,start,total),(prefix,len(points)-prefix));m+=1
    print('LN058 synthetic batch replay')
    print(f'fixed={len(fixed)} schedule_grid={n} wrap_grid={m}')
    print('same 5 complete; nonempty batches 5/4/3; paper cost 20/17/14; max wait 1/0/2')
    print('span 3 from slot 3 in 4 slots = 1+2; thin capacity rejects d')

if __name__=='__main__': main()
