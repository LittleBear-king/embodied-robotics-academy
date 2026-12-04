from itertools import product

# c=(schema, axis, epoch, key, target)
# a=(schema, axis, epoch, key, target) is a paper receipt only
# o=(schema, axis, epoch, source, key, stamp, value)
NOW=10
LIMIT=2
def join(c,a,o):
    ack='known' if c==a else 'none-or-mismatch'
    if o is None:
        return ack,'unavailable',None
    v,x,g,src,k,t,y=o
    if (v,x,g,k)!=c[:4] or src!='measured':
        return ack,'unrelated',None
    if t>NOW:
        return ack,'future',None
    if NOW-t>LIMIT:
        return ack,'stale',None
    return ack,'available',y-c[4]

def witness(c,a,o):
    admitted={(c[0],c[1],c[2],'measured',c[3])}
    ack=('none-or-mismatch','known')[a==c]
    if o is None:
        return ack,'unavailable',None
    if o[:5] not in admitted:
        return ack,'unrelated',None
    states={i:'available' for i in (8,9,10)}
    i=o[5]
    label=states.get(i,'future' if i>=11 else 'stale')
    delta=sum((o[6],-c[4])) if label=='available' else None
    return ack,label,delta

def check(c,a,o,expected=None):
    p,q=join(c,a,o),witness(c,a,o)
    if p!=q or (expected is not None and p!=expected):
        raise RuntimeError((c,a,o,p,q,expected))
    return p

def main():
    C=('v1','paper',4,3,6)
    def o(t,y,source='measured',tag='v1',axis='paper',epoch=4,key=3):
        return tag,axis,epoch,source,key,t,y
    cases=[
        (C,None,('known','unavailable',None)),
        (None,None,('none-or-mismatch','unavailable',None)),
        (C,o(10,6,'echo'),('known','unrelated',None)),
        (None,o(8,5),('none-or-mismatch','available',-1)),
        (C,o(7,6),('known','stale',None)),
        (C,o(11,6),('known','future',None)),
        (C,o(10,6,epoch=3),('known','unrelated',None)),
        (C,o(10,6,key=2),('known','unrelated',None)),
        (C,o(10,6,tag='v0'),('known','unrelated',None)),
        (C,o(10,6,axis='another'),('known','unrelated',None)),
        (C,o(10,6),('known','available',0)),
    ]
    for i,(a,obs,want) in enumerate(cases,1):
        print(i,*check(C,a,obs,want))
    count=0
    for v,x,g,k,y in product(('v0','v1'),('paper','another'),(3,4),(2,3),(0,6)):
        command=(v,x,g,k,y)
        pool=[None]+list(product(('v0','v1'),('paper','another'),(3,4),
                                ('echo','measured'),(2,3),range(7,12),(0,6)))
        for a,obs in product((None,C,command),pool):
            res=check(command,a,obs)
            if res[1:]!=check(command,None,obs)[1:]:
                raise RuntimeError(('ack coupled into observation',command,a,obs))
            count+=1
    print('grid',count,'with receipt removal; paper data only')
if __name__=='__main__':
    main()
