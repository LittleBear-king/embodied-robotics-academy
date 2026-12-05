from fractions import Fraction as Q
from itertools import product

# All events are paper labels, never device signals or actions.
def audit(subject,t,cut,episode,label):
    link,lt,available,ep,role=label
    flags=[]
    if ep!=episode:
        flags.append("episode")
    if link!=subject:
        flags.append("identity")
    if lt!=t:
        flags.append("event-time")
    if role!="correction":
        flags.append("role")
    if flags:
        return "no-pair",tuple(flags)
    if available>cut:
        return "retrospective-only",()
    return "paired",()

def key_audit(subject,t,cut,episode,label):
    link,lt,available,ep,role=label
    expected=(episode,subject,t,"correction")
    actual=(ep,link,lt,role)
    bit=sum(1<<k for k,(left,right) in enumerate(zip(expected,actual)) if left!=right)
    roles=("episode","identity","event-time","role")
    if bit:
        return ("no-pair",tuple(roles[k] for k in range(4) if bit & (1<<k)))
    return ("paired",()) if cut>=available else ("retrospective-only",())

def bounds(results):
    n=len(results)
    if not n:
        return None
    s=results.count("s")
    u=results.count("?")
    return Q(s,n),Q(s+u,n)

def outcomes(results):
    if not results:
        return None
    filled=tuple(tuple(y if x=="?" else x for x,y in zip(results,replacements))
                 for replacements in product(("s","f"),repeat=len(results)))
    rates=tuple(Q(r.count("s"),len(r)) for r in filled)
    return min(rates),max(rates)

def need(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    live=("late-state",4,5,"r1","correction")
    need(audit("late-state",4,5,"r1",live),("paired",()))
    need(audit("late-state",4,4,"r1",live),("retrospective-only",()))
    need(audit("early-state",1,6,"r1",live),("no-pair",("identity","event-time")))
    bad=("other",3,5,"r2","outcome")
    need(audit("late-state",4,9,"r1",bad),("no-pair",("episode","identity","event-time","role")))
    need(bounds(("s","f","?","?")),(Q(1,4),Q(3,4)))
    need(bounds(("s",)),(Q(1),Q(1)))
    need(bounds(("s","f","f","f")),(Q(1,4),Q(1,4)))
    need(bounds(()),None)
    n=m=0
    for sb,t,cut,ep,link,lt,avail,lep,role in product(("early","late"),range(4),range(5),
             ("r1","r2"),("early","late"),range(4),range(5),("r1","r2"),("correction","outcome")):
        args=(sb,t,cut,ep,(link,lt,avail,lep,role))
        need(audit(*args),key_audit(*args))
        n+=1
    for length in range(6):
        for vals in product(("s","f","?"),repeat=length):
            need(bounds(vals),outcomes(vals))
            m+=1
    need((n,m),(12800,364))
    print("8 anchors; 12800 label links and 364 censored-outcome ledgers, two independent oracles")
    print("late correction is retrospective, does not relabel the first error; [1/4,3/4] retains unknown outcomes")

if __name__=="__main__":
    main()
