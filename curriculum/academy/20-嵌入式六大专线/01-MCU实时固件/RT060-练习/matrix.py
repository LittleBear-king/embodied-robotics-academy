"""Synthetic review matrix; never runs a driver or touches external resources."""
from itertools import product
from collections import Counter
import sys

PHASES=("blocked","ready","pending","closed")
EVENTS=("permit","submit","done","cancel")
LEGAL={
 ("blocked","permit"):("ready","rearmed",0),
 ("ready","submit"):("pending","admitted",0),
 ("pending","done"):("closed","success",1),
 ("pending","cancel"):("closed","cancelled",1),
}


def lookup(phase,action,gen,source):
    if not gen:
        return phase,"stale",0
    if not source:
        return phase,"wrong-source",0
    return LEGAL.get((phase,action),(phase,"illegal-phase",0))


def oracle(phase,action,gen,source):
    if not gen or not source:
        return phase,("wrong-source" if gen else "stale"),0
    if phase=="pending" and action in ("done","cancel"):
        return "closed",("success" if action=="done" else "cancelled"),1
    if phase=="ready" and action=="submit":
        return "pending","admitted",0
    if phase=="blocked" and action=="permit":
        return "ready","rearmed",0
    return phase,"illegal-phase",0


def history(h,policy):
    phase="blocked"
    era=1
    ns=0
    trail=[]
    for event,g,authorized in h:
        if event=="reset":
            if authorized and g>era:
                era,phase,ns=g,"blocked",0
                trail.append(("inhibited",0))
            else:
                trail.append(("reset-denied",ns))
        else:
            phase,badge,inc=policy(phase,event,g==era,authorized)
            ns+=inc
            if ns>1:
                raise AssertionError("two terminal commits in one era")
            trail.append((badge,ns))
    return trail


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    count=Counter()
    for item in product(PHASES,EVENTS,(False,True),(False,True)):
        a=lookup(*item)
        check(a,oracle(*item))
        if a[1] in ("stale","wrong-source","illegal-phase"):
            check((a[0],a[2]),(item[0],0))
        count[a[1]]+=1
    check(count,{"stale":32,"wrong-source":16,"illegal-phase":12,
                 "rearmed":1,"admitted":1,"success":1,"cancelled":1})
    deck=(("permit",1,True),("submit",1,True),("done",1,True),("cancel",1,True),
          ("reset",2,True),("done",2,True),("permit",2,True),("done",1,False))
    fixed=(
         [deck[0],deck[1],deck[2],deck[2]],
         [deck[0],deck[1],deck[3],deck[2]],
         [deck[0],deck[1],deck[4],deck[2],deck[5],deck[6]],
    )
    expected=(
      [("rearmed",0),("admitted",0),("success",1),("illegal-phase",1)],
      [("rearmed",0),("admitted",0),("cancelled",1),("illegal-phase",1)],
      [("rearmed",0),("admitted",0),("inhibited",0),("stale",0),("illegal-phase",0),("rearmed",0)],
    )
    for h,want in zip(fixed,expected):
        check(history(h,lookup),want)
        check(history(h,oracle),want)
    n=0
    for h in product(deck,repeat=4):
        check(history(h,lookup),history(h,oracle))
        n+=1
    print(f"{sum(count.values())} matrix cells; 3 fixed histories; {n} ordered histories")
    if "report" in sys.argv:
        print(*sorted(count.items()))
        for h in expected:
            print(*h)


if __name__=="__main__":
    main()
