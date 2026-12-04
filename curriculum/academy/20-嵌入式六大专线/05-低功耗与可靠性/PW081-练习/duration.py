"""Finite paper interval model. No external inputs or I/O except stdout."""
from itertools import product

def decide(lo,hi,k):
    return 'reached' if lo>=k else 'below' if hi<k else 'ambiguous'

def scan(rows):
    lower=upper=known=possible=0
    for label,width in rows:
        known=known+width if label=='A' else 0
        possible=possible+width if label!='N' else 0
        lower=max(lower,known); upper=max(upper,possible)
    return lower,upper

def oracle(rows):
    vals=[]
    for picks in product(('N','A'),repeat=sum(label=='?' for label,width in rows)):
        it=iter(picks)
        tape=''.join((next(it) if label=='?' else label)*w for label,w in rows)
        vals.append(max(map(len,tape.split('N'))))
    return min(vals),max(vals)

def main():
    anchors=[
        ((('A',2),('N',1),('A',2)),3,(2,2),'below'),
        ((('A',2),('?',1),('A',2)),3,(2,5),'ambiguous'),
        ((('A',2),('A',1)),3,(3,3),'reached'),
        ((('?',3),),3,(0,3),'ambiguous'),
        ((('A',1),('?',1),('N',1)),3,(1,2),'below'),
        ((('A',3),('?',2)),3,(3,5),'reached'),
        ((),3,(0,0),'below'),
        ((('N',3),),1,(0,0),'below'),
    ]
    for rows,k,expected,label in anchors:
        if scan(rows)!=expected or oracle(rows)!=expected or decide(*expected,k)!=label:
            raise RuntimeError((rows,k))
    checked=0
    for n in range(6):
        for rows in product(tuple(product('AN?', (1,2))), repeat=n):
            a,b=scan(rows),oracle(rows)
            if a!=b:
                raise RuntimeError(rows)
            for k in range(1,12):
                expected='below' if k>b[1] else 'ambiguous' if b[0]<k else 'reached'
                if decide(*a,k)!=expected:
                    raise RuntimeError((rows,k))
                checked+=1
    print(f'anchors={len(anchors)} checks={checked} no_io=true')
if __name__=='__main__':
    main()
