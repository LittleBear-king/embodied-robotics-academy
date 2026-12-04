from itertools import product
from math import lcm


def slot(t,p,phase,strict):
    if p<=0 or not 0<=phase<p:
        raise ValueError('invalid schedule')
    return t+(phase-t)%p if not strict else t+1+(phase-t-1)%p


def chain(source,outer,inner,compute=(0,0),strict=(False,False)):
    if min(compute)<0:
        raise ValueError('negative cost')
    a=slot(source,*outer,strict[0])
    b=slot(a+compute[0],*inner,strict[1])
    e=b+compute[1]
    return a,b,e,e-source


def direct(source,outer,inner,compute,strict):
    chosen=[]
    cursor=source
    for (period,phase),cost,late in zip((outer,inner),compute,strict):
        while True:
            if not late and (cursor-phase)%period==0:
                break
            late=False
            cursor+=1
        chosen.append(cursor)
        cursor+=cost
    return (*chosen,cursor,cursor-source)


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


if __name__=='__main__':
    check(chain(0,(8,0),(2,0),(1,1)),(0,2,3,3))
    check(chain(1,(8,0),(2,0),(1,1)),(8,10,11,10))
    check(chain(0,(8,0),(2,1),(1,1)),(0,1,2,2))
    check(chain(0,(8,0),(2,1),(1,1),(False,True)),(0,3,4,4))
    check(chain(0,(8,0),(2,0),(0,0),(True,False)),(8,8,8,8))
    try:
        slot(0,2,2,False)
    except ValueError:
        pass
    else:
        raise AssertionError('bad schedule accepted')
    check([chain(t,(8,0),(2,0),(1,1))[-1] for t in range(8)],
          [3,10,9,8,7,6,5,4])
    check([chain(t,(5,0),(2,0),(1,0))[-1] for t in (0,5,10)],[2,1,2])
    check(chain(1,(8,1),(2,1),(1,1)),(1,3,4,3))
    try:
        chain(0,(8,0),(2,0),(-1,0))
    except ValueError:
        pass
    else:
        raise AssertionError('negative cost accepted')
    count=0
    for po,pi,fo,fi,co,ci,so,si in product(
        range(1,6),range(1,6),range(5),range(5),
        range(3),range(3),(False,True),(False,True)):
        if fo>=po or fi>=pi:
            continue
        t=lcm(po,pi)
        for source in range(t):
            args=(source,(po,fo),(pi,fi),(co,ci),(so,si))
            check(chain(*args),direct(*args))
            nxt=chain(source+t,*args[1:])
            a,b,e,d=chain(*args)
            check(nxt,(a+t,b+t,e+t,d))
            count+=1
    print('fixed: same ratio latency 3 vs 2; strict boundary -> 4; late event -> 10')
    print('independent virtual schedules:',count)
