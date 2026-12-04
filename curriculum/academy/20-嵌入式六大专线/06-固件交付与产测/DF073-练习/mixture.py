from fractions import Fraction as F
from itertools import product

A=((8,1),(1,1))
B=((2,0),(7,6))


def profile(rows):
    if not rows or any(n<=0 or not 0<=k<=n for n,k in rows):
        raise ValueError('invalid count or unsupported stratum')
    return F(sum(k for n,k in rows),sum(n for n,k in rows)),tuple(F(k,n) for n,k in rows)


def compare(a,b):
    n,n_parts=profile(a)
    m,m_parts=profile(b)
    if len(n_parts)!=len(m_parts):
        return 'NO_OVERLAP'
    return n,m,n_parts,m_parts,sum(n_parts)/len(n_parts),sum(m_parts)/len(m_parts)


def eq(actual,expected):
    if actual!=expected:
        raise RuntimeError((actual,expected))


def main():
    eq(compare(A,B),(F(2,9),F(6,9),(F(1,8),F(1)),(F(0),F(6,7)),F(9,16),F(3,7)))
    eq(compare(((1,0),(1,1)),((2,0),(2,2))),
       (F(1,2),F(1,2),(F(0),F(1)),(F(0),F(1)),F(1,2),F(1,2)))
    eq(compare(((1,0),),B),'NO_OVERLAP')
    eq(compare(((1,0),(1,0)),((1,1),(1,1)))[-2:],(F(0),F(1)))
    fixed=4
    for bad in ((),((0,0),),((2,3),)):
        try:
            profile(bad)
        except ValueError:
            fixed+=1
        else:
            raise RuntimeError('invalid stratum accepted')
    options=tuple((n,k) for n in range(1,4) for k in range(n+1))
    total=0
    for x,y,z,w in product(options,repeat=4):
        def oral(p,q):
            n,k=p
            m,j=q
            # Equal weighting can be represented as two equal repeated populations.
            return F(k*m+j*n,2*n*m)
        actual=compare((x,y),(z,w))
        eq(actual[-2:],(oral(x,y),oral(z,w)))
        total+=1
    print(f'PASS fixed={fixed} independent={total} synthetic_only')


if __name__=='__main__':
    main()
