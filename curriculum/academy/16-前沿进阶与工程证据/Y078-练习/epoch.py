"""Paper category labels, no actual commands, queues, device or clock."""
from itertools import product

def must(ok,where):
    if not ok:
        raise RuntimeError(where)

def snapshot(key,submitted,drawn,booked,flip,flip_first):
    def note(t):
        return int(flip<t or (flip==t and flip_first))
    states=tuple(key==note(t) for t in (submitted,drawn,booked))
    result=('NO_ENTRY' if not states[0] else
            'NOT_CURRENT_IN_PAPER' if not states[1] or not states[2] else
            'PAPER_ENTRY')
    return states,result

def timeline(key,submitted,drawn,booked,flip,flip_first):
    rank=0 if flip_first else 4
    items=sorted(((submitted,1,'in'),(drawn,2,'read'),(booked,3,'book'),
                  (flip,rank,'flip')))
    era=0
    values=[]
    eligible=False
    answer=None
    for _,_,name in items:
        if name=='flip':
            era=1
            continue
        hit=(era==key)
        values.append(hit)
        if name=='in':
            eligible=hit
            if not hit:
                answer='NO_ENTRY'
        elif eligible and not hit:
            answer='NOT_CURRENT_IN_PAPER'
        elif name=='book' and answer is None:
            answer='PAPER_ENTRY'
    return tuple(values),answer

def main():
    a=snapshot(0,1,3,5,4,True)
    b=snapshot(0,1,3,4,4,False)
    c=snapshot(0,1,3,4,4,True)
    must(a==((True,True,False),'NOT_CURRENT_IN_PAPER'),'between read and book')
    must(b==((True,True,True),'PAPER_ENTRY'),'old historical paper entry')
    must(c==((True,True,False),'NOT_CURRENT_IN_PAPER'),'flip order')
    n=0
    for key,submitted,drawn,booked,flip,rule in product(
            (0,1),range(7),range(7),range(7),range(7),(False,True)):
        if submitted<=drawn<=booked:
            args=key,submitted,drawn,booked,flip,rule
            must(snapshot(*args)==timeline(*args),args)
            n+=1
    must(n==2352,n)
    print('old paper accepted at in/read, not current at book after epoch flip')
    print('same-slot flip-first rejects paper entry; book-first preserves history')
    print(f'independent point snapshot vs event-order checks={n}')
if __name__=='__main__':
    main()
