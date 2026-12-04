from itertools import product

# Paper-only visibility measure; fields are nonnegative integer ticks.
def measure(loss, expiry, detect, period, lag, phase):
    cutoff=expiry if detect is None else min(expiry,loss+detect)
    first=cutoff+(phase-cutoff)%period
    return max(0,first+lag-loss)

def enumeration(loss, expiry, detect, period, lag, phase):
    for t in range(max(expiry,loss)+period+1):
        due=(t>=expiry) or (detect is not None and t-loss>=detect)
        if t%period==phase and due:
            return max(0,t+lag-loss)
    raise RuntimeError('unreachable in admitted finite domain')

def envelope(loss, expiry, detect, period, lag):
    end=min(expiry,loss+detect) if detect is not None else expiry
    return max(0,end + period-1 + lag - loss)

def check(loss,expiry,detect,period,lag,want=None):
    result=tuple(measure(loss,expiry,detect,period,lag,p) for p in range(period))
    other=tuple(enumeration(loss,expiry,detect,period,lag,p) for p in range(period))
    if result!=other or max(result)!=envelope(loss,expiry,detect,period,lag) or (want is not None and result!=want):
        raise RuntimeError((loss,expiry,detect,period,lag,result,other,want))
    return result,max(result)

def main():
    cases=[
        ((5,9,None,3,1),(5,6,7)),
        ((5,9,1,3,1),(2,3,4)),
        ((5,9,8,3,1),(5,6,7)),
        ((5,4,None,3,1),(2,0,1)),
        ((5,1,None,3,1),(0,0,0)),
        ((5,9,0,1,0),(0,)),
        ((0,0,None,2,0),(0,1)),
        ((4,4,2,4,2),(2,3,4,5)),
    ]
    for i,(args,want) in enumerate(cases,1):
        print(i,*check(*args,want=want))
    count=0
    phases=0
    for args in product(range(7), range(8), (None,0,1,4), range(1,6),range(4)):
        values,_=check(*args)
        if len(values)!=args[3]:
            raise RuntimeError('phase count')
        count+=1
        phases+=len(values)
    print('grid',count,phases,'paper expiry only, no operation')
if __name__=='__main__':
    main()
