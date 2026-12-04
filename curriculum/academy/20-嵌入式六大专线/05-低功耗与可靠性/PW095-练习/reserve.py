"""Paper resources only. No power controls or reboot operations."""
from itertools import product

def assess(stocks,paths,reserve,valid):
    if not valid or not stocks or not paths:
        return 'unknown',None
    outcomes=set()
    for stock,path in product(stocks,paths):
        e=stock[0]-sum(q[0] for q in path)-reserve[0]
        t=stock[1]-sum(q[1] for q in path)-reserve[1]
        outcomes.add((e>=0,t>=0))
    flags={e and t for e,t in outcomes}
    return ('covered' if flags=={True} else 'excluded' if flags=={False} else 'mixed'),tuple(sorted(outcomes))

def reference(stocks,paths,reserve,valid):
    if not valid or not stocks or not paths:
        return 'unknown',None
    results=[]
    for e,t in stocks:
        for raw in paths:
            slots=[list(range(e)),list(range(t))]
            flags=[True,True]
            for a,b in (*raw,reserve):
                for i,cost in enumerate((a,b)):
                    for _ in range(cost):
                        if slots[i]:
                            slots[i].pop()
                        else:
                            flags[i]=False
            results.append(tuple(flags))
    successes=sum(all(x) for x in results)
    return ('excluded' if not successes else 'covered' if successes==len(results) else 'mixed'),tuple(sorted(set(results)))

def main():
    job=(((2,2),(1,1)),)
    reserve=(1,1)
    cases=[
        (((4,4),),job,reserve,True,('covered',((True,True),))),
        (((5,3),(3,5)),job,reserve,True,('excluded',((False,True),(True,False)))),
        (((4,4),(3,5)),job,reserve,True,('mixed',((False,True),(True,True)))),
        (((3,3),),job,(0,0),True,('covered',((True,True),))),
        (((3,3),),job,reserve,True,('excluded',((False,False),))),
        (((4,4),),job,reserve,False,('unknown',None)),
        ((),job,reserve,True,('unknown',None)),
        (((4,4),),(),reserve,True,('unknown',None)),
    ]
    for a,b,c,d,w in cases:
        if assess(a,b,c,d)!=w or reference(a,b,c,d)!=w:
            raise RuntimeError((a,b,c,d))
    vals=tuple(product(range(3),repeat=2))
    count=0
    for s0,s1,a,b,r in product(vals,repeat=5):
        args=((s0,s1),((a,b),(b,)),r,True)
        if assess(*args)!=reference(*args):
            raise RuntimeError(args)
        count+=1
    print(f'anchors=8 checks={count} joint_counterexample=excluded no_io=true')
if __name__=='__main__':
    main()
