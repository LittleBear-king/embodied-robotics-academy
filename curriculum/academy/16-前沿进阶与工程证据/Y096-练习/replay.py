"""Abstract paper cards, not actual inference, clock, hardware or service."""
from itertools import product

def must(ok,detail):
    if not ok:
        raise SystemExit(str(detail))

def recurrence(jobs,capacity):
    accepted=[]; out=[]
    t=0
    for release,work,size,due in jobs:
        left=sum(m for f,m in accepted if release<f)
        if left+size>capacity:
            out.append(None)
        else:
            t=max(t,release)+work
            accepted.append((t,size))
            out.append(t)
    return tuple(out)

def slot_oracle(jobs,capacity):
    queue=[]
    out=[None]*len(jobs)
    end=max(x[0] for x in jobs)+sum(x[1] for x in jobs)
    for tick in range(end):
        for i,(release,work,size,_) in enumerate(jobs):
            if release==tick and sum(m for _,_,m in queue)+size<=capacity:
                queue.append((i,work,size))
        if queue:
            i,w,m=queue.pop(0)
            if w==1:
                out[i]=tick+1
            else:
                queue.insert(0,(i,w-1,m))
    return tuple(out)

def classed(jobs,results):
    return tuple("not-admitted" if f is None else "timely" if f<=r[3] else "late"
                 for r,f in zip(jobs,results))

def main():
    cards=((0,2,2,2),(0,1,1,2),(0,1,1,3),(2,1,2,4))
    finish=recurrence(cards,3)
    must(finish==slot_oracle(cards,3)==(2,3,None,4),finish)
    must(classed(cards,finish)==("timely","late","not-admitted","timely"),finish)
    atom=tuple(product(range(3),(1,2),(1,2),(1,2,3)))
    n=0
    for jobs in product(atom,repeat=3):
        if not jobs[0][0]<=jobs[1][0]<=jobs[2][0]:
            continue
        for capacity in range(1,5):
            a=recurrence(jobs,capacity)
            must(a==slot_oracle(jobs,capacity),(jobs,capacity,a))
            n+=1
    print("finish=(2,3,None,4) deadline_classes=timely,late,not-admitted,timely")
    print(f"independent_schedule_cases={n}")

if __name__=="__main__":
    main()
