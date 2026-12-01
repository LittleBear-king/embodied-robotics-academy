"""Synthetic torque/speed table and zero drift; no real dynamometer or measurement."""
from fractions import Fraction as F
from itertools import product

ZERO=(F(1,2),F(9,10))
ROWS=((F(1),F(13,5),F(30)),(F(2),F(-3,10),F(60)),(F(3),F(24,5),F(90)))
ERR=F(1,10)

def zero(t,a,b):
    assert 0<=t<=4
    return (1-t/4)*a+t/4*b

def interval(t,obs):
    center=obs-zero(t,*ZERO)
    vals=[obs+s*ERR-zero(t,ZERO[0]+a*ERR,ZERO[1]+b*ERR)
          for s,a,b in product((-1,1),repeat=3)]
    assert (min(vals),max(vals))==(center-2*ERR,center+2*ERR)
    return center,min(vals),max(vals)

def main():
    rs=[interval(t,x) for t,x,_ in ROWS]
    assert [r[0] for r in rs]==[2,-1,4]
    # angular rate coefficient of pi when the time unit changes from toy minute to toy second
    omega_pi=[2*rpm/60 for _,_,rpm in ROWS]
    p_pi=[r[0]*w for r,w in zip(rs,omega_pi)]
    assert p_pi==[2,-2,12]
    corrections=[p/w+zero(row[0],*ZERO) for row,p,w in zip(ROWS,p_pi,omega_pi)]
    assert corrections==[row[1] for row in ROWS]
    assert sum(p_pi)!=sum(r[0]*w for r,w in zip(rs,reversed(omega_pi)))
    # Shared zero drift is a systematic term, not three independent terms.
    plus=[interval(t,x)[0] for t,x,_ in ROWS]
    assert all(raw-ZERO[0]!=truth for (_,raw,_),truth in zip(ROWS,plus))
    print('PASS: interpolation vs corner bounds, time pairing, signs and symbolic pi scaling')
    print('Synthetic signed powers in units of pi:',p_pi,'torque bounds:',[(lo,hi) for _,lo,hi in rs])
    print('No actual instrument, mounting, wiring, test, settings or approval.')

if __name__=='__main__':
    main()
