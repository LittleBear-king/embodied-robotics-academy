"""Paper accounting only; no power measurements."""
from itertools import combinations_with_replacement, product

def calc(root,board,peripheral,layout):
    if layout!='disjoint':
        return ('unknown' if layout=='unknown' else 'overlap'),None
    lo=root[0]-board[1]-peripheral[1]
    hi=root[1]-board[0]-peripheral[0]
    state='positive' if lo>0 else 'negative' if hi<0 else 'zero' if lo==hi==0 else 'mixed'
    return state,(lo,hi)

def oracle(root,board,peripheral,layout):
    if layout=='unknown':
        return 'unknown',None
    if layout=='nested':
        return 'overlap',None
    values={r-c-p for r,c,p in product(*(range(l,h+1) for l,h in (root,board,peripheral)))}
    signs={int(v>0)-int(v<0) for v in values}
    states={frozenset({-1}):'negative',frozenset({0}):'zero',frozenset({1}):'positive'}
    return states.get(frozenset(signs),'mixed'),(min(values),max(values))

def main():
    anchors=[
        ((10,11),(4,5),(3,4),'disjoint',('positive',(1,4))),
        ((9,9),(5,5),(4,4),'disjoint',('zero',(0,0))),
        ((8,9),(5,5),(5,5),'disjoint',('negative',(-2,-1))),
        ((8,11),(4,5),(4,4),'disjoint',('mixed',(-1,3))),
        ((9,10),(4,5),(4,4),'disjoint',('mixed',(0,2))),
        ((10,11),(4,5),(3,4),'nested',('overlap',None)),
        ((10,11),(4,5),(3,4),'unknown',('unknown',None)),
        ((0,0),(0,0),(0,0),'disjoint',('zero',(0,0))),
    ]
    for a,b,c,d,want in anchors:
        if calc(a,b,c,d)!=want or oracle(a,b,c,d)!=want:
            raise RuntimeError((a,b,c,d))
    intervals=tuple(combinations_with_replacement(range(6),2))
    count=0
    for args in product(intervals,intervals,intervals,('disjoint','nested','unknown')):
        if calc(*args)!=oracle(*args):
            raise RuntimeError(args)
        count+=1
    print(f'anchors=8 checks={count} no_io=true')
if __name__=='__main__':
    main()
