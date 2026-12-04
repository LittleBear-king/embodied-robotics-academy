from itertools import product

def bound(a,b):
    # (run, identity, clock, event, low, high)
    ar,ai,ac,ae,al,ah=a
    br,bi,bc,be,bl,bh=b
    if (ar,ai,ac)!=(br,bi,bc) or (ae,be)!=('entry','return'):
        return 'incomparable',None,None
    if al>ah or bl>bh:
        return 'invalid-interval',None,None
    if bh<al:
        return 'impossible-order',None,None
    return 'bounded', (max(0,bl-ah),bh-al), 'effective-event-unknown'

def oracle(a,b):
    tags=(a[:3]==b[:3], (a[3],b[3])==('entry','return'))
    if tags!=(True,True):
        return 'incomparable',None,None
    x=range(a[4],a[5]+1)
    y=range(b[4],b[5]+1)
    if not x or not y:
        return 'invalid-interval',None,None
    d={j-i for i,j in product(x,y) if j>=i}
    if not d:
        return 'impossible-order',None,None
    return 'bounded',(min(d),max(d)),'effective-event-unknown'

def check(a,b,want=None):
    got,other=bound(a,b),oracle(a,b)
    if got!=other or (want is not None and got!=want):
        raise RuntimeError((a,b,got,other,want))
    return got

def make(t,l,h,run=4,identity=3,clock='paper'):
    return run,identity,clock,t,l,h

def main():
    a=make('entry',2,4)
    U='effective-event-unknown'
    cases=[
        (a,make('return',7,8),('bounded',(3,6),U)),
        (a,make('return',3,6),('bounded',(0,4),U)),
        (a,make('return',0,2),('bounded',(0,0),U)),
        (a,make('return',0,1),('impossible-order',None,None)),
        (a,make('return',4,3),('invalid-interval',None,None)),
        (a,make('return',7,8,clock='other'),('incomparable',None,None)),
        (a,make('return',7,8,identity=2),('incomparable',None,None)),
        (a,make('return',7,8,run=3),('incomparable',None,None)),
        (a,make('queued',7,8),('incomparable',None,None)),
    ]
    for i,(x,y,w) in enumerate(cases,1):
        print(i,*check(x,y,w))
    count=0
    for p,q,r,s in product(range(-2,5),repeat=4):
        x,y=make('entry',p,q),make('return',r,s)
        w=check(x,y)
        check(make('entry',p+9,q+9),make('return',r+9,s+9),w)
        count+=1
    print('grid',count,'and translated epochs; effective event never assumed')
if __name__=='__main__':
    main()
