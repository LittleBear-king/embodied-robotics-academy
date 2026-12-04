"""Fictional frame scheduling metric; no camera, device or service."""
from itertools import combinations, product

def forward(n,frames,events,delay):
    energy=n+2*len(frames)
    times=[]
    for start,end,due in events:
        first=next((f for f in frames if start<=f<end and f+delay<=due),None)
        times.append(None if first is None else first+delay-start)
    return energy,tuple(times)

def oracle(n,frames,events,delay):
    energy=sum(1+2*(t in frames) for t in range(n))
    times=[]
    for start,end,due in events:
        arrivals=[t-start for t in range(start,due+1)
                  if start<=t-delay<end and t-delay in frames]
        times.append(min(arrivals,default=None))
    return energy,tuple(times)

def main():
    e=((1,2,3),(4,6,6),(7,8,8))
    cases=[
        (8,tuple(range(8)),e,1,(24,(1,1,1))),
        (8,(0,2,4,6),e,1,(16,(None,1,None))),
        (8,(1,3,5,7),e,1,(16,(1,2,1))),
        (8,(1,3,5,7),e,2,(16,(2,None,None))),
        (8,(),e,0,(8,(None,None,None))),
        (8,(1,),((0,1,3),),0,(10,(None,))),
        (8,(1,),((1,2,2),),1,(10,(1,))),
        (0,(),(),0,(0,())),
    ]
    for n,frames,events,d,want in cases:
        if forward(n,frames,events,d)!=want or oracle(n,frames,events,d)!=want:
            raise RuntimeError((n,frames,events,d))
    n=5
    combinations_f=tuple(f for k in range(n+1) for f in combinations(range(n),k))
    events=tuple((a,b,c) for a in range(n) for b in range(a+1,n+1) for c in range(a,n+2))
    checks=0
    for f,e,d in product(combinations_f,events,range(3)):
        args=(n,f,(e,),d)
        if forward(*args)!=oracle(*args):
            raise RuntimeError(args)
        checks+=1
    print(f'anchors=8 checks={checks} no_io=true')
if __name__=='__main__':
    main()
