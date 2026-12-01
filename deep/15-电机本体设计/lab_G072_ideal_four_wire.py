"""Paper-only ideal two/four-role potential equations. No wiring or excitation."""
from fractions import Fraction as F

RCOLD=F(4)
ALPHA=F(1,100)
DT=F(20)
I=F(1,2)
OFFSET=F(3,25)
CONTACTS=(F(3,10),F(7,10))

def obs(current, target, left, right, offset):
    inside=current*target+offset
    outside=current*(left+target+right)+offset
    return inside,outside

def derive(plus,minus):
    return tuple((p-m)/(2*I) for p,m in zip(plus,minus))

def main():
    warm=RCOLD*(1+ALPHA*DT)
    pos=obs(I,warm,*CONTACTS,OFFSET)
    neg=obs(-I,warm,*CONTACTS,OFFSET)
    r4,r2=derive(pos,neg)
    assert (r4,r2)==(F(24,5),F(29,5))
    assert r2-r4==sum(CONTACTS)==1
    assert r4/(1+ALPHA*DT)==RCOLD
    assert r2/(1+ALPHA*DT)!=RCOLD
    assert obs(I,warm,F(1,2),F(1,2),OFFSET)==pos
    assert pos[0]/I!=r4
    # A hypothetical wrongly matched thermal reference is not a correction.
    assert r4/(1+ALPHA*F(15))!=RCOLD
    # Independently reconstructed voltages at each pair, using equation residuals.
    for sign,reads in ((1,pos),(-1,neg)):
        assert all(y-OFFSET==sign*I*r for y,r in zip(reads,(r4,r2)))
    print('PASS: two-vs-four boundary, odd/even separation, contact ambiguity, temperature correction')
    print('Synthetic warm R4/R2, series aggregate, corrected cold:',r4,r2,r2-r4,RCOLD)
    print('No actual wiring, excitation, procedure, material or instrument.')

if __name__=='__main__':
    main()
