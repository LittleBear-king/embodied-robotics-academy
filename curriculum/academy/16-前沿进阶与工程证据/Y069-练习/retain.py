"""Only invented paper tokens; no execution, external input, or state writes."""
from itertools import product

# Each slot has at most one event; identity is the enclosing case.
# A paper outcome has a visible outcome tag and independent contract tag.
SLOTS=(('P','a','v1'),('X',None,None),('Q','a','v2'),
       ('Q','b','v1'),('Q','a','v1'),('Q','a','v1'))

def must(ok, info):
    if not ok:
        raise RuntimeError(info)

def fold(rows, cutoff):
    pred=None
    closed=False
    labels=set()
    mismatched=0
    for slot,kind,value,version in rows:
        if slot>cutoff:
            break
        if kind=='P':
            pred=(value,version)
        elif kind=='X':
            closed=True
        elif kind=='Q':
            if pred is not None and pred[1]==version:
                labels.add(value)
            else:
                mismatched+=1
    if pred is None:
        status='NO_PREDICTION'
    elif not labels:
        status='UNRESOLVED'
    elif len(labels)>1:
        status='CONFLICT'
    else:
        status='MATCH' if pred[0] in labels else 'MISMATCH'
    return pred,status,closed,mismatched

def direct(flags,cutoff):
    p,x,w,b,a,repeat=(bool(f and i<=cutoff) for i,f in enumerate(flags))
    table={(False,False):'UNRESOLVED',(False,True):'MISMATCH',
           (True,False):'MATCH',(True,True):'CONFLICT'}
    state=table[a or repeat,b] if p else 'NO_PREDICTION'
    unmatched=int(w)+(int(b)+int(a)+int(repeat) if not p else 0)
    return ('a','v1') if p else None,state,x,unmatched

def main():
    rows=tuple((i,*s) for i,s in enumerate(SLOTS))
    must(fold(rows,1)==(('a','v1'),'UNRESOLVED',True,0),'frozen cutoff')
    must(fold(rows,2)==(('a','v1'),'UNRESOLVED',True,1),'wrong edition')
    must(fold(rows,3)==(('a','v1'),'MISMATCH',True,1),'late outcome')
    must(fold(rows,4)==(('a','v1'),'CONFLICT',True,1),'conflicting evidence')
    cases=0
    for flags in product((False,True),repeat=6):
        active=tuple(r for r,f in zip(rows,flags) if f)
        for end in range(-1,7):
            must(fold(active,end)==direct(flags,end),(flags,end))
            cases+=1
    must(cases==512,cases)
    print('cutoffs 1/2/3/4: UNRESOLVED, UNRESOLVED, MISMATCH, CONFLICT')
    print('timeout is not erased; prediction remains (a,v1); old cutoff unchanged')
    print('independent snapshot comparisons=512')

if __name__=='__main__':
    main()
