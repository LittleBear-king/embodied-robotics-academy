"""Toy shared-offset ledger. Only literal synthetic records."""
from itertools import combinations_with_replacement, product

def compatible(a,b,p,q,k,l,valid):
    if not valid or a>b or p>q or k>l:
        return 'unknown'
    lo,hi=max(a,k+p),min(b,l+q)
    if lo>hi:
        return 'none'
    return 'all' if lo==a and hi==b else 'partial'

def oracle(a,b,p,q,k,l,valid):
    if not valid or a>b or p>q or k>l:
        return 'unknown'
    flags={any(k<=u-s<=l for s in range(p,q+1)) for u in range(a,b+1)}
    return 'all' if flags=={True} else 'none' if flags=={False} else 'partial'

def shared(a,b,frames):
    lo,hi=a,b
    for p,q,k,l in frames:
        lo=max(lo,k+p); hi=min(hi,l+q)
    return tuple(range(lo,hi+1))

def main():
    anchors=[
        ((-2,2,0,1,0,1,True),'partial'),
        ((0,2,0,1,0,1,True),'all'),
        ((-2,-1,0,1,0,1,True),'none'),
        ((2,2,0,1,0,1,True),'all'),
        ((2,2,0,1,0,1,False),'unknown'),
        ((3,1,0,1,0,1,True),'unknown'),
        ((1,1,1,1,0,0,True),'all'),
        ((0,0,-2,-2,0,1,True),'none'),
    ]
    for args,label in anchors:
        if compatible(*args)!=label or oracle(*args)!=label:
            raise RuntimeError(args)
    ranges=tuple(combinations_with_replacement(range(-2,3),2))
    single=0
    for (a,b),(p,q),(k,l),valid in product(ranges,ranges,ranges,(False,True)):
        if compatible(a,b,p,q,k,l,valid)!=oracle(a,b,p,q,k,l,valid):
            raise RuntimeError((a,b,p,q,k,l))
        single+=1
    frames=((0,1,0,1),(3,4,0,1))
    if shared(-2,5,frames)!=() or shared(-2,5,(frames[0],))!=(0,1,2) or shared(-2,5,(frames[1],))!=(3,4,5):
        raise RuntimeError('shared disjoint anchor')
    pairs=0
    events=tuple((*d,*w) for d,w in product(ranges,repeat=2))
    for (a,b),left,right in product(ranges,events,events):
        known=tuple(u for u in range(a,b+1) if all(
            any(k<=u-s<=l for s in range(p,q+1)) for p,q,k,l in (left,right)))
        if shared(a,b,(left,right))!=known:
            raise RuntimeError((a,b,left,right))
        pairs+=1
    print(f'anchors=8 single={single} shared_pairs={pairs} disjoint_witness=1 no_io=true')
if __name__=='__main__':
    main()
