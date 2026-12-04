from itertools import product


def play(xs,h,seed):
    if h<0 or (xs and abs(xs[0]-seed)>h):
        raise ValueError('invalid initial branch')
    y=seed
    out=[]
    for x in xs:
        y=min(x+h,max(x-h,y))
        out.append(y)
    return out


def reference(xs,h,seed):
    out=[seed]
    for x in xs:
        err=x-out[-1]
        adjustment=(max(abs(err)-h,0))*(1 if err>=0 else -1)
        out.append(out[-1]+adjustment)
    return out[1:]


def shift(xs,n,history):
    if not 0<=n<=len(history):
        raise ValueError('invalid history')
    series=history+xs
    start=len(history)-n
    return series[start:start+len(xs)]


def difference(a,b):
    if len(a)!=len(b):
        raise ValueError('incomparable grid lengths')
    return [y-x for x,y in zip(a,b)]


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    ramp=[0,1,2,3,4]
    check(play(ramp,1,-1),shift(ramp,1,[-1]))
    xs=[0,1,2,3,4,3,2,1,1,1]
    p=play(xs,1,-1)
    d=shift(xs,1,[-1])
    check(p,[-1,0,1,2,3,3,3,2,2,2])
    check(d,[-1,0,1,2,3,4,3,2,1,1])
    check(difference(xs,p),[-1,-1,-1,-1,-1,0,1,1,1,1])
    check(difference(xs,d),[-1,-1,-1,-1,-1,1,1,1,0,0])
    fast=[0,2,4,6]
    check(difference(fast,play(fast,1,-1)),[-1]*4)
    check(difference(fast,shift(fast,1,[-2])),[-2]*4)
    check(play(xs,0,0),shift(xs,0,[]))
    for fn,args in ((play,([0],-1,0)),(play,([0],1,2)),(shift,([0],1,[]))):
        try:
            fn(*args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid fixture accepted')
    check(play([0,3,0],1,0),[0,2,1])
    check(play([0,0],1,0),[0,0])
    check(play([0,0,3,3,0,0],1,0),[0,0,2,2,1,1])
    check(play([-x for x in xs],1,1),[-y for y in p])
    check(play([x+5 for x in xs],1,4),[y+5 for y in p])
    n=0
    for h,xs in product(range(4),product(range(-2,3),repeat=5)):
        xs=list(xs)
        for seed in range(xs[0]-h,xs[0]+h+1):
            check(play(xs,h,seed),reference(xs,h,seed))
            n+=1
    print('fixed ramp ambiguity, reversal and dwell contrasts passed')
    print('independent branch comparisons:',n)
