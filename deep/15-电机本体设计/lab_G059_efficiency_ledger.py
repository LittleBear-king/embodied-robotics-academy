"""Manufactured drive ledgers only; no device, test or performance claim."""
from fractions import Fraction as F

# role tag, interval duration, electrical inward, mechanical outward, losses, storage gain rate
ROWS=[
    ("motor_A",F(1),F(12),F(8),(F(2),F(1),F(1)),F(0)),
    ("motor_B",F(3),F(10),F(9),(F(1,2),F(1,4),F(1,4)),F(0)),
    ("stopped_energized",F(1),F(3),F(0),(F(2),F(1),F(0)),F(0)),
    ("idle_no_input",F(1),F(0),F(0),(F(0),F(0),F(0)),F(0)),
    ("regen",F(2),F(-8),F(-10),(F(1),F(1,2),F(1,2)),F(0)),
    ("accelerating",F(1),F(13),F(8),(F(2),F(1),F(1)),F(1)),
]

def residual(row):
    _,_,e,m,loss,store=row
    if None in loss:
        return None
    return e-m-sum(loss)-store

def eta(row):
    _,_,e,m,_,_=row
    if e>0 and m>=0:
        return "motor",m/e
    if m<0 and e<=0:
        return "regen",(-e)/(-m)
    return "undefined",None

def main():
    assert all(residual(r)==0 for r in ROWS)
    assert [eta(r) for r in ROWS[:5]]==[
        ('motor',F(2,3)),('motor',F(9,10)),('motor',F(0)),
        ('undefined',None),('regen',F(4,5))]
    mot=ROWS[:2]
    mechanical=sum(t*m for _,t,_,m,_,_ in mot)
    electrical=sum(t*e for _,t,e,_,_,_ in mot)
    loss=sum(t*sum(d) for _,t,_,_,d,_ in mot)
    assert electrical-mechanical==loss==7
    assert mechanical/electrical==F(5,6)!=sum(eta(r)[1] for r in mot)/2
    swapped=[]
    for i,r in enumerate(mot):
        tag,t,e,m,ls,st=r
        swapped.append((tag,t,e,mot[1-i][3],ls,st))
    assert [residual(r) for r in swapped]==[-1,1]
    assert sum(residual(r) for r in swapped)==0
    r=ROWS[0]
    assert residual(r[:4]+((F(2),None,F(1)),F(0))) is None
    assert residual(ROWS[-1][:-1]+(F(0),))==1
    print('PASS: signed balance, mode-separated denominators, storage, aggregation and missing data')
    print('synthetic cycle ratio',mechanical/electrical,'swapped row residuals',*[residual(r) for r in swapped])
    print('No actual map, motor, test, deployment or rating.')

if __name__=='__main__':
    main()
