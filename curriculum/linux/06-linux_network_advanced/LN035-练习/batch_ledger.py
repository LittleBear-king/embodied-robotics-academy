"""SYNTHETIC ONLY: virtual batch sizes and labelled paper backlog."""
from itertools import product

OFFERS=(1,0,5,0,0,3,0,0)


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def action(q,offer,cap,bound,permit):
    arrived=min(offer,cap-q)
    before=q+arrived
    served=min(bound,before) if permit else 0
    return arrived,offer-arrived,served,before-served


def reference(q,offer,cap,bound,permit):
    waiting=[("old",i) for i in range(q)]
    admitted,missed,served=[],[],[]
    for i in range(offer):
        token=("new",i)
        if len(waiting)<cap:
            waiting.append(token)
            admitted.append(token)
        else:
            missed.append(token)
    for _ in range(bound if permit else 0):
        if waiting:
            served.append(waiting.pop(0))
    check(len(set(waiting+missed+served)),q+offer)
    return len(admitted),len(missed),len(served),len(waiting)


def replay(bound,cap=6,threshold=1,offers=OFFERS):
    holding=[]
    rows=[]
    waits=[]
    for t,offer in enumerate(offers):
        feasible=len(holding)+min(offer,cap-len(holding))
        permit=feasible>=threshold
        moved=action(len(holding),offer,cap,bound,permit)
        check(moved,reference(len(holding),offer,cap,bound,permit))
        a,m,s,left=moved
        holding.extend((t,k) for k in range(a))
        done=holding[:s]
        del holding[:s]
        waits.extend(t-birth for birth,_ in done)
        rows.append((t,offer,a,m,bound,int(permit),s,left,tuple(t-birth for birth,_ in done)))
    batches=sum(int(r[6]>0) for r in rows)
    done=len(waits)
    return rows,(batches,done,sum(r[3] for r in rows),len(holding),
                 3*batches+done,max(waits,default=None))


def main():
    low,small=replay(2)
    high,large=replay(4)
    fixed=[
        (small,(6,9,0,0,27,2)),(large,(4,9,0,0,21,1)),
        (low[2][6:],(2,3,(0,0))), (high[2][6:],(4,1,(0,0,0,0))),
        (low[4][6:],(1,0,(2,))), (high[3][6:],(1,0,(1,))),
        (replay(4,threshold=4,offers=(1,0,0))[1],(0,0,0,1,0,None)),
        (replay(4,offers=(1,0,0))[1],(1,1,0,0,4,0)),
        (replay(4,cap=4)[1],(3,8,1,0,17,0)),
        (action(3,1,3,2,True),(0,1,2,1)),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for cap in range(7):
        for q,o,b,p in product(range(cap+1),range(6),range(1,6),(False,True)):
            check(action(q,o,cap,b,p),reference(q,o,cap,b,p))
            n+=1
    check(n,1680)
    print("SYNTHETIC ONLY: t offer admit not-admitted max permitted served pending waits")
    for name,r,s in (("bound2",low,small),("bound4",high,large)):
        print(name,*r,sep="\n")
        print("batches done denied pending cost max-wait:",s)
    print(f"{len(fixed)} fixed + {n} independent label contrasts passed")


if __name__=="__main__":
    main()
