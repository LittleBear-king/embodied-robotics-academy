"""Paper shapes and in-memory token keys, not an actual runtime."""
from itertools import product

SEQ=(2,3,2,4,3,1,4,2)

def must(ok,info):
    if not ok:
        raise RuntimeError(info)

def bucket(n):
    if 1<=n<=4:
        return 2 if n<=2 else 4
    return None

def lru(seq,capacity):
    recent=[]
    flags=[]
    for x in seq:
        flags.append(x in recent)
        recent=[x]+[t for t in recent if t!=x]
        recent=recent[:capacity]
    return tuple(flags)

def distance(seq,capacity):
    flags=[]
    for i,x in enumerate(seq):
        older=[j for j in range(i) if seq[j]==x]
        flags.append(bool(older) and len(set(seq[max(older)+1:i]))<capacity)
    return tuple(flags)

def key(n,dtype,axes,sem,epoch):
    return n,dtype,axes,sem,epoch

def main():
    b=tuple(map(bucket,SEQ))
    exact=lru(SEQ,2); coarse=lru(b,2)
    must((sum(exact),sum(coarse),sum(SEQ),sum(b))==(1,6,21,24),'anchors')
    must(bucket(0) is None and bucket(5) is None,'not supported')
    base=key(4,'paperI','slot,feat','mask1','v1')
    alternatives=(key(4,'paperF','slot,feat','mask1','v1'),
                  key(4,'paperI','feat,slot','mask1','v1'),
                  key(4,'paperI','slot,feat','mask2','v1'),
                  key(4,'paperI','slot,feat','mask1','v2'))
    must(lru((base,*alternatives,base),8)==(False,False,False,False,False,True),
         'shape alone not identity')
    checks=0
    for n in range(1,8):
        for s in product(range(1,5),repeat=n):
            for c in (1,2,3):
                must(lru(s,c)==distance(s,c),(s,c))
                checks+=1
    must(checks==65532,checks)
    masks=0
    for n in range(1,5):
        for prefix,pad in product(product((-1,0,1),repeat=n),(-2,0,2)):
            full=prefix+(pad,)*(bucket(n)-n)
            valid=tuple(i<n for i in range(len(full)))
            must(sum(v for v,keep in zip(full,valid) if keep)==sum(prefix),
                 (prefix,pad))
            masks+=1
    must(masks==360,masks)
    print('exact hits=1/8; bucket hits=6/8; logical slots=21; allocated=24')
    print('shape alone fails five-key distinction; out-of-range unsupported')
    print('recency vs reuse distance=65532; mask prefix comparisons=360')

if __name__=='__main__':
    main()
