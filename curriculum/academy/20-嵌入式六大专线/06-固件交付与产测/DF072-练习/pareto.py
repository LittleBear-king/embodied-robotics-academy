from fractions import Fraction as F
from itertools import product
from collections import Counter


CATEGORIES=('A','B','C')


def chart(planned, observations):
    if len(planned)!=len(set(planned)) or set(observations)-set(planned):
        raise ValueError('scope conflict')
    counts=Counter()
    unknown=defective=0
    for unit in planned:
        marks=observations.get(unit)
        if marks is None:
            unknown+=1
        else:
            unique=set(marks)
            if unique-set(CATEGORIES):
                raise ValueError('unmapped category')
            defective+=bool(unique)
            counts.update(unique)
    inspected=len(planned)-unknown
    incidence=sum(counts.values())
    bars=[]
    running=0
    for cat,n in sorted(counts.items(),key=lambda t:(-t[1],t[0])):
        running+=n
        bars.append((cat,n,F(n,inspected),F(running,incidence)))
    return inspected,unknown,defective,tuple(bars)


def check(a,b):
    if a!=b:
        raise RuntimeError((a,b))


def main():
    ids=('u1','u2','u3','u4','u5')
    check(chart(ids,{'u1':('A','A','B'),'u2':('A',),'u3':(),'u4':('C',)}),
          (4,1,3,(('A',2,F(1,2),F(1,2)),('B',1,F(1,4),F(3,4)),('C',1,F(1,4),F(1)))))
    check(chart(ids,{}),(0,5,0,()))
    check(chart(ids,{i:() for i in ids}),(5,0,0,()))
    check(chart(('u1',),{'u1':('A','B','C')}),(1,0,1,(
        ('A',1,F(1),F(1,3)),('B',1,F(1),F(2,3)),('C',1,F(1),F(1)))))
    check(F(20,100)>F(5,10),False)
    check(F(20,25)>F(5,6),False)
    templates=((None,(0,0,0,0,0)),((),(1,0,0,0,0)),
               (('A','A'),(1,1,1,0,0)),(('B',),(1,1,0,1,0)),
               (('A','C'),(1,1,1,0,1)),(('A','B','C'),(1,1,1,1,1)))
    count=0
    for rows in product(templates,repeat=3):
        scores=tuple(map(sum,zip(*(row[1] for row in rows))))
        m,d,*marginal=scores
        ordered=tuple(sorted((j for j,n in enumerate(marginal) if n>0),
                             key=lambda j:(-marginal[j],j)))
        expected=tuple((CATEGORIES[j],marginal[j],F(marginal[j],m),
                        F(sum(marginal[k] for k in ordered[:i+1]),sum(marginal)))
                       for i,j in enumerate(ordered))
        observed={k:row[0] for k,row in zip(ids[:3],rows)}
        check(chart(ids[:3],observed),(m,3-m,d,expected))
        count+=1
    print(f'PASS fixed=6 independent={count} synthetic_only')


if __name__=='__main__':
    main()
