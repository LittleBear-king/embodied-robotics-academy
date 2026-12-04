from itertools import product

def observe(read, requests):
    baseline = previous = read()
    out=[]
    for x in requests:
        now = read()
        if now < previous:
            out.append(('invalid-clock', None))
            break
        age = now-baseline
        out.append(('open' if age < x else 'elapsed', age))
        previous=now
    return tuple(out)

def pack(ticks, limits):
    prior, j = iter(ticks), 0
    def clock():
        nonlocal j
        j += 1
        return next(prior)
    return observe(clock,limits),j

def oracle(ticks, limits):
    end = next((i for i in range(len(limits)) if ticks[i+1]<ticks[i]),len(limits))
    due = [(ticks[0]+d) for d in limits]
    answers = [('elapsed' if t>=bound else 'open',t-ticks[0])
               for bound,t in zip(due[:end],ticks[1:end+1])]
    if end < len(limits):
        answers.append(('invalid-clock',None))
    return tuple(answers),len(answers)+1

def check(ticks,limits,want=None):
    a=pack(ticks,limits)
    triple=(a,pack(ticks,limits),pack(ticks,limits))
    b=oracle(ticks,limits)
    if triple!=(b,b,b) or (want is not None and a!=want):
        raise RuntimeError((ticks,limits,triple,b,want))
    return a

def main():
    anchors=(
      ((10,),(),((),1)),
      ((10,10,12,13),(3,3,3),((('open',0),('open',2),('elapsed',3)),4)),
      ((7,7),(0,),((('elapsed',0),),2)),
      ((12,13,12,18),(3,3,3),((('open',1),('invalid-clock',None)),3)),
      ((12,14,13),(5,5),((('open',2),('invalid-clock',None)),3)),
      ((2,8),(3,),((('elapsed',6),),2)),
      ((22,22,24,25),(3,3,3),((('open',0),('open',2),('elapsed',3)),4)),
    )
    for i,(ticks,d,want) in enumerate(anchors,1):
        print(i,check(ticks,d,want))
    count=0
    for n in range(5):
        for ticks in product(range(4),repeat=n+1):
            for limits in product((0,1,3),repeat=n):
                ans=check(ticks,limits)
                check(tuple(t+29 for t in ticks),limits,ans)
                count+=1
    print('exhaustive',count,'triple-run and translated epochs')
if __name__=='__main__':
    main()
