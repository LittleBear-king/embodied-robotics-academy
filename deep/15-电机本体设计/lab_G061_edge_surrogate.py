"""Dimensionless edge bands and bookkeeping only; no process or fabrication settings."""
from fractions import Fraction as F
from itertools import product

X,Y=F(6),F(2)
# label -> paper band width, toy retained magnetic proxy, toy local loss multiplier
CASES={'A':(F(1,8),F(3,4),F(3,2)), 'B':(F(1,4),F(9,10),F(7,5))}

def hand(e,k,h):
    f=(2*e*(X+Y)-4*e*e)/(X*Y)
    return f,1-f*(1-k),1+f*(h-1)

def tile(e,k,h):
    assert 0<=e<min(X,Y)/2
    xs=[e,X-2*e,e]
    ys=[e,Y-2*e,e]
    vals=[(a*b,1 if (i,j)==(1,1) else k,1 if (i,j)==(1,1) else h)
          for (i,a),(j,b) in product(enumerate(xs),enumerate(ys))]
    assert sum(a for a,_,_ in vals)==X*Y
    return (sum(a for t,(a,_,_) in enumerate(vals) if t!=4)/(X*Y),
            sum(a*b for a,b,_ in vals)/(X*Y),sum(a*c for a,_,c in vals)/(X*Y))

def main():
    got={}
    for name,row in CASES.items():
        got[name]=hand(*row)
        assert got[name]==tile(*row)
        e=row[0]
        thin=2*e*(X+Y)/(X*Y)
        assert thin-got[name][0]==4*e*e/(X*Y)>0
        print(name,'edge share, retained proxy, loss proxy:',*got[name])
    assert got['A'][0]<got['B'][0]
    assert got['A'][1]<got['B'][1] and got['A'][2]<got['B'][2]
    assert hand(F(0),F(1,2),F(5))==(0,1,1)
    print('PASS: exact shell vs nine-tile ledger, corner correction and conflicting rankings')
    print('No actual process, steel properties, limit or approval.')

if __name__=='__main__':
    main()
