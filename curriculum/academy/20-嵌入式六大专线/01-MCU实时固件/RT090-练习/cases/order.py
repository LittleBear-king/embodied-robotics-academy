from itertools import product,permutations
from collections import deque

ALPHABET=('load','check','revise','finish')
def step(state,e,policy):
    item,seen=state
    if e=='load':
        return ('A',None),False
    if e=='check':
        return (item,item),False
    if e=='revise' and item is not None:
        return ('B',seen),False
    if e=='finish':
        return state,(item is not None and seen is not None
                     and (policy=='cached' or item==seen))
    return state,False

def machine(rows,policy):
    state=(None,None)
    outputs=[]
    for e in rows:
        state,flag=step(state,e,policy)
        outputs.append(flag)
    return tuple(outputs)

def oracle(rows):
    item=seen=None
    ref=[]
    for i,e in enumerate(rows):
        if e=='load':
            item,seen='unset',None
        if e=='revise' and item is not None:
            item='changed'
        if e=='check':
            seen=item
        ref.append(e=='finish' and item=='changed' and seen=='unset')
    return tuple(ref)

def delta(rows):
    return tuple(x!=y for x,y in zip(machine(rows,'fresh'),machine(rows,'cached')))

def breadth():
    q=deque([((),((None,None),(None,None)))])
    visited={((None,None),(None,None))}
    while q:
        path,pair=q.popleft()
        for e in ALPHABET:
            a,ar=step(pair[0],e,'fresh')
            b,br=step(pair[1],e,'cached')
            if ar!=br:
                return path+(e,),len(visited)
            if (a,b) not in visited:
                visited.add((a,b))
                q.append((path+(e,),(a,b)))
    raise RuntimeError('no disagreement')

def main():
    first,states=breadth()
    test=('load','check','revise','finish')
    if first!=test:
        raise RuntimeError((first,test))
    print('shortest',first,'visited',states)
    count=0
    for n in range(7):
        for seq in product(ALPHABET,repeat=n):
            mismatch=delta(seq)
            if mismatch!=oracle(seq) or (n<4 and any(mismatch)):
                raise RuntimeError((seq,mismatch))
            count+=1
    orders=list(permutations(ALPHABET))
    failing=[r for r in orders if any(delta(r))]
    if failing!=[test]:
        raise RuntimeError(failing)
    print('permutations',len(orders),'disagree',len(failing))
    print('grid',count,'symbolic only')
if __name__=='__main__':
    main()
