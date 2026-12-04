from itertools import product

def run(wait, timeout, gap, arrivals, end=12):
    ready=0
    rows=[]
    for i,(arrival,service) in enumerate(arrivals):
        start=max(ready,arrival)
        duration=min(wait,timeout) if i==0 else service
        done=start+duration
        rows.append((start,done,done>end))
        ready=done+gap
    return tuple(rows)

def label(record, coverage, deadline):
    if record is not None:
        lo,hi=record
        if hi<=deadline:
            return "TIMELY"
        return "LATE" if lo>deadline else "UNKNOWN"
    return "EXPIRED_AT_POINT" if coverage else "UNKNOWN"

def ref(wait,timeout,gap,arrivals,end):
    t=0
    trace=[]
    for i,(arrival,cost) in enumerate(arrivals):
        while t<arrival:
            t+=1
        s=t
        spent=0
        while spent<(wait if i==0 else cost):
            if i==0 and spent==timeout:
                break
            spent+=1
            t+=1
        trace.append((s,t,t>end))
        for _ in range(gap):
            t+=1
    return tuple(trace)

def eq(x,y):
    if x!=y:
        raise AssertionError((x,y))

def main():
    data=((0,0),(2,3),(4,2))
    fast=run(2,6,1,data)
    timeout=run(9,6,1,data)
    eq(fast,((0,2,False),(3,6,False),(7,9,False)))
    eq(timeout,((0,6,False),(7,10,False),(11,13,True)))
    eq(run(6,6,1,data),timeout)
    eq(run(9,4,1,data),((0,4,False),(5,8,False),(9,11,False)))
    eq(run(9,6,0,data),((0,6,False),(6,9,False),(9,11,False)))
    eq(label((6,6),True,6),"TIMELY")
    eq(label(None,True,6),"EXPIRED_AT_POINT")
    eq(label(None,False,6),"UNKNOWN")
    eq(label((5,7),True,6),"UNKNOWN")
    eq(label((7,7),False,6),"LATE")
    eq(label((4,6),False,6),"TIMELY")
    eq(label((7,9),True,6),"LATE")
    n=0
    for w,d,g,a,b,x,y,e in product(range(8),range(1,7),range(3),range(4),range(4),range(1,4),range(1,4),(8,12)):
        tasks=((0,0),(a,x),(max(a,b),y))
        eq(run(w,d,g,tasks,e),ref(w,d,g,tasks,e))
        n+=1
    print(f"SYNTHETIC ONLY PASS: 12 fixed checks; {n} independent tick contrasts")
    print("Fast starts 0/3/7 end 9; first wait expires starts 0/7/11 end 13; round limit 12")
    print("Receipt at cutoff and local expiry can free the same slot; different evidence")

if __name__=="__main__":
    main()
