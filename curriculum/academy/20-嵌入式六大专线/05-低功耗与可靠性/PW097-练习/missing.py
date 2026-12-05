"""Synthetic masks on abstract piecewise-constant cells; no measures or I/O."""
from itertools import product

def hide(truth,keep,widths):
    return tuple((w,x if k else None) for w,x,k in zip(widths,truth,keep))

def direct(rows,upper):
    got=sum(w*x for w,x in rows if x is not None)
    gap=sum(w for w,x in rows if x is None)
    if gap and upper is None:
        return got,None,gap
    return got,got+gap*(upper or 0),gap

def witness(rows,upper):
    gap=sum(x is None for w,x in rows for _ in range(w))
    vals=tuple(x for w,x in rows for _ in range(w) if x is not None)
    if gap and upper is None:
        return sum(vals),None,gap
    missing=sum(x is None for _,x in rows)
    worlds=[]
    for p in product(range((upper or 0)+1),repeat=missing):
        it=iter(p)
        complete=tuple((w,next(it) if x is None else x) for w,x in rows)
        worlds.append(sum(x for w,x in complete for _ in range(w)))
    return min(worlds),max(worlds),gap

def main():
    cases=[
        (((2,1),(1,None),(1,2)),3,(4,7,1)),
        (((2,1),(1,None),(1,2)),None,(4,None,1)),
        (((2,0),(1,2)),None,(2,2,0)),
        (((2,None),(1,2)),3,(2,8,2)),
        (((1,None),(1,None)),3,(0,6,2)),
        (((2,0),),3,(0,0,0)),
        ((),None,(0,0,0)),
        (((2,None),),0,(0,0,2)),
    ]
    for rows,u,want in cases:
        if direct(rows,u)!=want or witness(rows,u)!=want:
            raise RuntimeError((rows,u))
    n=4
    count=0
    for trace,keep,widths in product(product(range(3),repeat=n),
                                     product((False,True),repeat=n),
                                     product((1,2),repeat=n)):
        rows=hide(trace,keep,widths)
        actual=sum(x*w for x,w in zip(trace,widths))
        got=direct(rows,2)
        if got!=witness(rows,2) or not got[0]<=actual<=got[1]:
            raise RuntimeError((trace,keep,widths))
        count+=1
    x=hide((1,0,2),(True,False,True),(2,1,1))
    y=hide((1,3,2),(True,False,True),(2,1,1))
    if x!=y or direct(x,3)!=(4,7,1):
        raise RuntimeError('nonidentifiability anchor')
    print(f'anchors=8 checks={count} hidden_totals=4/7 no_io=true')
if __name__ == '__main__':
    main()
