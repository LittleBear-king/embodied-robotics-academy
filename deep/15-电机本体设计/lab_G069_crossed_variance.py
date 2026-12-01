"""Synthetic crossed random-effect bookkeeping, not actual measurement capability."""
from fractions import Fraction as F

P,O,R=3,2,2
pe=(-4,0,4)
oe=(-1,1)
po=((-1,1),(0,0),(1,-1))
rep=(F(-1,2),F(1,2))
Y=[[[10+pe[i]+oe[j]+po[i][j]+rep[k] for k in range(R)]
    for j in range(O)] for i in range(P)]

def avg(x):
    vals=list(x)
    return sum(vals)/len(vals)

def decompose(y):
    assert all(v is not None for row in y for cell in row for v in cell)
    cell=[[avg(z) for z in row] for row in y]
    part=[avg(row) for row in cell]
    op=[avg(row[j] for row in cell) for j in range(O)]
    mu=avg(part)
    sp=O*R*sum((z-mu)**2 for z in part)
    so=P*R*sum((z-mu)**2 for z in op)
    si=R*sum((cell[i][j]-part[i]-op[j]+mu)**2 for i in range(P) for j in range(O))
    se=sum((z-cell[i][j])**2 for i in range(P) for j in range(O) for z in y[i][j])
    assert sp+so+si+se==sum((z-mu)**2 for row in y for box in row for z in box)
    mp,mo,mi,me=sp/(P-1),so/(O-1),si/((P-1)*(O-1)),se/(P*O*(R-1))
    var=(me,(mi-me)/R,(mo-mi)/(P*R),(mp-mi)/(O*R))
    assert min(var)>=0
    return (sp,so,si,se),var

def main():
    ss,var=decompose(Y)
    assert ss==(128,12,8,3)
    assert var==(F(1,2),F(7,4),F(4,3),F(15))
    ratio=sum(var[:3])/sum(var)
    assert ratio==F(43,223)
    # Separate manufactured process summary, not inferred from the gauge parts.
    lo,hi,mu,sigma=map(F,(0,20,11,2))
    cp=(hi-lo)/(6*sigma)
    cpk=min(hi-mu,mu-lo)/(3*sigma)
    assert (cp,cpk)==(F(5,3),F(3,2))
    print('PASS: analytic orthogonal squares vs crossed table, role-separated capability example')
    print('synthetic variance ratio',ratio,'separate process examples',cp,cpk)
    print('No acceptance criteria, real gauge, production capability, testing or approval.')

if __name__=='__main__':
    main()
