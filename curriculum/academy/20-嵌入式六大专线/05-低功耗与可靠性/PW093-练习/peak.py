"""Fictional phase-ambiguity ledger. No motor or battery model."""
from itertools import product

def direct(a,b,shifts):
    if not shifts:
        return 'unknown',None,None
    n=len(a)
    peaks=tuple(max(1+2*a[i]+2*b[(i-shift)%n] for i in range(n)) for shift in shifts)
    lo,hi=min(peaks),max(peaks)
    state='below' if hi<=3 else 'above' if lo>3 else 'unresolved'
    total=n+2*sum(a)+2*sum(b)
    return state,(lo,hi),total

def reference(a,b,shifts):
    if not shifts:
        return 'unknown',None,None
    n=len(a)
    p={i for i,x in enumerate(a) if x}
    raw={i for i,x in enumerate(b) if x}
    seen=[]
    for shift in shifts:
        q={(i+shift)%n for i in raw}
        seen.append(5 if p&q else 3 if p|q else 1)
    label='unresolved' if 5 in seen and any(x!=5 for x in seen) else 'above' if 5 in seen else 'below'
    return label,(min(seen),max(seen)),n+len(p)*2+len(raw)*2

def main():
    a=(1,0,1,0)
    z=(0,0,0,0)
    cases=[
        (a,a,(0,),('above',(5,5),12)),
        (a,a,(1,),('below',(3,3),12)),
        (a,a,(0,1),('unresolved',(3,5),12)),
        (a,a,(),('unknown',None,None)),
        (a,z,(0,1),('below',(3,3),8)),
        (z,z,(0,1),('below',(1,1),4)),
        (a,a,(0,2),('above',(5,5),12)),
        (a,a,(1,3),('below',(3,3),12)),
    ]
    for x,y,s,want in cases:
        if direct(x,y,s)!=want or reference(x,y,s)!=want:
            raise RuntimeError((x,y,s))
    vals=tuple(product((0,1),repeat=4))
    count=0
    for a,b,keep in product(vals,vals,vals):
        s=tuple(i for i,k in enumerate(keep) if k)
        if direct(a,b,s)!=reference(a,b,s):
            raise RuntimeError((a,b,s))
        count+=1
    print(f'anchors=8 checks={count} same_total=12 split_peak=3/5 no_io=true')
if __name__=='__main__':
    main()
