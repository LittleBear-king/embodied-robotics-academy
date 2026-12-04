"""Fictional energy ledger, not a measuring tool."""
from itertools import combinations_with_replacement, product

def assess(off,on,pair):
    if pair!='match':
        return 'unknown' if pair=='missing' else 'unpaired',None
    lo,hi=on[0]-off[1],on[1]-off[0]
    label=('more' if lo>0 else 'less' if hi<0 else 'same' if lo==hi==0 else 'mixed')
    return label,(lo,hi)

def oracle(off,on,pair):
    if pair=='missing':
        return 'unknown',None
    if pair=='different':
        return 'unpaired',None
    diffs={y-x for x,y in product(range(off[0],off[1]+1),range(on[0],on[1]+1))}
    signs={int(d>0)-int(d<0) for d in diffs}
    result={frozenset((-1,)):'less',frozenset((0,)):'same',frozenset((1,)):'more'}
    return result.get(frozenset(signs),'mixed'),(min(diffs),max(diffs))

def main():
    anchors=[
        ((10,11),(14,15),'match',('more',(3,5))),
        ((10,11),(8,9),'match',('less',(-3,-1))),
        ((10,10),(10,10),'match',('same',(0,0))),
        ((10,12),(12,14),'match',('mixed',(0,4))),
        ((10,12),(11,13),'match',('mixed',(-1,3))),
        ((10,11),(8,9),'different',('unpaired',None)),
        ((10,11),(14,15),'missing',('unknown',None)),
        ((0,0),(0,1),'match',('mixed',(0,1))),
    ]
    for x,y,p,want in anchors:
        if assess(x,y,p)!=want or oracle(x,y,p)!=want:
            raise RuntimeError((x,y,p))
    ranges=tuple(combinations_with_replacement(range(8),2))
    count=0
    for x,y,p in product(ranges,ranges,('match','missing','different')):
        if assess(x,y,p)!=oracle(x,y,p):
            raise RuntimeError((x,y,p))
        count+=1
    print(f'anchors={len(anchors)} checks={count} no_io=true')
if __name__=='__main__':
    main()
