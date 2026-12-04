from itertools import product

C,Q,F = 3,5,1
def ring(events):
    slots, head, used = [None]*C,0,0
    trace=[]
    for burst,drain in events:
        actual = min(used,drain)
        for _ in range(actual):
            slots[head]=None
            head=(head+1)%C
            used-=1
        remaining=Q-F
        accepted=cap=budget=0
        for item,cost in burst:
            if remaining < cost:
                budget += 1
            else:
                remaining -= cost
                if used == C:
                    cap += 1
                else:
                    slots[(head+used)%C] = item
                    used += 1
                    accepted += 1
        trace.append((tuple(slots[(head+i)%C] for i in range(used)),
                      accepted,cap,budget,F+Q-F-remaining,actual))
    return trace

def model(events):
    q, trace=[],[]
    for burst,drain in events:
        actual=min(len(q),drain)
        q=q[drain:]
        original=len(q)
        admitted=[]
        for j,(item,cost) in enumerate(burst):
            if F+sum(c for _,c in admitted)+cost <= Q:
                admitted.append((item,cost))
        writes = admitted[:C-original]
        q += [x for x,_ in writes]
        trace.append((tuple(q),len(writes),len(admitted)-len(writes),
                      len(burst)-len(admitted),F+sum(c for _,c in admitted),actual))
    return trace

def check(events,want=None):
    a,b=ring(events),model(events)
    if a != b or (want is not None and a != want):
        raise RuntimeError((events,a,b,want))
    for (burst,_), (q,k,d,m,cost,actual) in zip(events,a):
        if not (len(burst)==k+d+m and F<=cost<=Q and len(q)<=C):
            raise RuntimeError(('bound',events,a))
    return a

def main():
    cases=[
        ((),[]),
        ((((),2),),[((),0,0,0,1,0)]),
        ((((('A',2),('B',2),('C',1)),0),),[(('A','B'),2,0,1,5,0)]),
        ((((('A',1),('B',1),('C',1),('D',1),('E',1)),0),),
         [(('A','B','C'),3,1,1,5,0)]),
        ((((('A',1),('B',1),('C',1)),0),((('D',2),('E',2)),2)),
         [(('A','B','C'),3,0,0,4,0),(('C','D','E'),2,0,0,5,2)]),
        ((((('A',3),('B',2),('C',1)),0),),[(('A','C'),2,0,1,5,0)]),
        ((((('A',1),('B',1),('C',1)),0),((('D',2),('E',2),('F',1)),0)),
         [(('A','B','C'),3,0,0,4,0),(('A','B','C'),0,2,1,5,0)]),
    ]
    for i,(events,want) in enumerate(cases,1):
        print(i,check(events,want))
    pool = [(tuple((str(i),c) for i,c in enumerate(b)),d)
            for b,d in product(((),(2,), (1,1),(1,1,1,1),(3,2,1),(2,2,1)),(0,1,3))]
    count=0
    for n in range(5):
        for events in product(pool,repeat=n):
            check(events)
            count+=1
    print('exhaustive',count)
if __name__=='__main__':
    main()
