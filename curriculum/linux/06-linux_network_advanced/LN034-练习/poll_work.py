"""SYNTHETIC ONLY: in-memory paper slots, no sockets, drivers or clocks."""
from itertools import product

OFFERS=(0,1,0,3,0,1,0,0)
FREQUENT=(1,)*8
SPARSE=(1,0,1,0,1,0,1,0)


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def step(q,offer,cap,go,quota):
    admitted=min(offer,cap-q)
    ready=q+admitted
    served=min(quota,ready) if go else 0
    return ready-served,admitted,offer-admitted,served


def oracle(q,offer,cap,go,quota):
    live=list(range(q))
    missed=[]
    accepted=[]
    for item in range(q,q+offer):
        if len(live)==cap:
            missed.append(item)
        else:
            live.append(item)
            accepted.append(item)
    done=[]
    for _ in range(quota if go else 0):
        if live:
            done.append(live.pop(0))
    check(sorted(live+done+missed),list(range(q+offer)))
    return len(live),len(accepted),len(missed),len(done)


def run(offers,schedule,cap=3,quota=2):
    q=0
    rows=[]
    for tick,(offer,go) in enumerate(zip(offers,schedule,strict=True)):
        old=q
        q,a,m,s=step(q,offer,cap,go,quota)
        check((q,a,m,s),oracle(old,offer,cap,go,quota))
        state="not-called" if not go else "empty" if not s else "nonempty"
        rows.append((tick,offer,go,a,m,s,q,state))
    # calls, empty calls, admitted, shortfall, actual service, remaining, cost
    calls=sum(r[2] for r in rows)
    a,m,s=(sum(r[k] for r in rows) for k in (3,4,5))
    return rows,(calls,sum(r[-1]=="empty" for r in rows),a,m,s,q,2*calls+s)


def main():
    f,fa=run(OFFERS,FREQUENT)
    s,sa=run(OFFERS,SPARSE)
    fixed=[
        (fa,(8,4,5,0,5,0,21)),
        (sa,(4,1,5,0,5,0,13)),
        (f[0][-1],"empty"),(s[1][-1],"not-called"),
        (f[3][3:7],(3,0,2,1)),(s[3][3:7],(3,0,0,3)),
        (s[4][3:7],(0,0,2,1)),
        (run(OFFERS,SPARSE,cap=2)[1],(4,1,4,1,4,0,12)),
        (step(3,1,3,True,2),(1,0,1,2)),
        (step(1,0,3,True,0),(1,0,0,0)),
        (run((1,),(0,))[1],(0,0,1,0,0,1,0)),
    ]
    for g,w in fixed:
        check(g,w)
    n=0
    for cap in range(6):
        for q,offer,go,quota in product(range(cap+1),range(6),(0,1),range(5)):
            check(step(q,offer,cap,go,quota),oracle(q,offer,cap,go,quota))
            n+=1
    check(n,1260)
    print("SYNTHETIC ONLY: tick offer called admitted missed serviced pending outcome")
    for name,rows,result in (("frequent",f,fa),("spaced",s,sa)):
        print(name,*rows,sep="\n")
        print("calls empty admitted missed done pending cost:",result)
    print(f"{len(fixed)} fixed + {n} independent slot contrasts passed")


if __name__=="__main__":
    main()
