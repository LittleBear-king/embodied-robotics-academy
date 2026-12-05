"""Paper timing slots only. No threads, clocks, tracing, or real inputs."""
from collections import Counter
from itertools import product

def must(ok, where):
    if not ok:
        raise RuntimeError(where)

# r release; a stage-one availability; b stage-two availability;
# p and q useful work; t handoff; w explicit warm-work slots.
def ledger(r,a,b,p,q,t,w):
    first=max(r,a)
    ready=first+p+t
    second=max(ready,b)
    end=second+q+w
    return end,(first-r,p,t,second-ready,w,q)

def ticks(r,a,b,p,q,t,w):
    t0=r
    out=[]
    phase=0
    left=p
    while phase!=6:
        if phase==0:
            if t0>=a:
                phase=1
                continue
        elif phase==1:
            if not left:
                phase,left=2,t
                continue
            left-=1
        elif phase==2:
            if not left:
                phase=3
                continue
            left-=1
        elif phase==3:
            if t0>=b:
                phase,left=4,w
                continue
        elif phase==4:
            if not left:
                phase,left=5,q
                continue
            left-=1
        else:
            if not left:
                phase=6
                continue
            left-=1
        out.append(phase)
        t0+=1
    counts=Counter(out)
    return t0,tuple(counts[i] for i in range(6))

def main():
    profiles=((0,1,10,2,3,0,0),(0,1,9,2,3,2,1),(0,1,0,2,3,2,1),
              (0,1,0,2,3,0,0),(0,1,2,2,3,2,1))
    expected=(13,13,9,6,9)
    for x,end in zip(profiles,expected):
        actual,parts=ledger(*x)
        must(actual==end and sum(parts)==actual-x[0],(x,parts))
        must((actual,parts)==ticks(*x),x)
    n=0
    for args in product(range(3),range(4),range(8),range(1,4),
                        range(1,4),range(4),range(3)):
        a,b=ledger(*args),ticks(*args)
        must(a==b and sum(a[1])==a[0]-args[0],(args,a,b))
        n+=1
    must(n==10368,n)
    print('paper finishes: local-wait13, move-wait13, move-early9, local-free6, move-again9')
    print('useful work always 5; move overhead 3 is not end-to-end delta')
    print('event algebra vs discrete slot checks=10368')

if __name__=='__main__':
    main()
