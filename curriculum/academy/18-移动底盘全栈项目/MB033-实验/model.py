from math import sin,cos,hypot,pi,isfinite,log2
from pathlib import Path
import json

def step(state,v,w,t,kind):
    if t<0 or not all(map(isfinite,(*state,v,w,t))): raise ValueError('finite and nonnegative time')
    x,y,theta=state
    p=w*t/2
    m=theta+p
    if kind=='arc':
        k=sin(p)/p if p else 1.
    elif kind=='half':
        k=1.
    else: raise ValueError('kind')
    return (x+v*t*k*cos(m),y+v*t*k*sin(m),theta+2*p)

def compare(n,T=1.):
    if type(n) is not int or n<1: raise ValueError('positive partitions')
    Q=(0.,0.,0.)
    P=Q
    for _ in range(n):
        P=step(P,1.,pi/2,T/n,'half')
        Q=step(Q,1.,pi/2,T/n,'arc')
    r=2/pi
    expected=(r*sin(pi*T/2),r*(1-cos(pi*T/2)),pi*T/2)
    return (n,hypot(P[0]-expected[0],P[1]-expected[1]),hypot(Q[0]-expected[0],Q[1]-expected[1]))

if __name__=='__main__':
    card=json.loads(Path(__file__).with_name('cases.json').read_text())
    rows=[compare(n) for n in card['partitions']]
    print('N   midpoint_err   arc_err   graph (log base 2 units)')
    floor=min(p for _,p,_ in rows if p>0)
    for n,p,q in rows:
        print(f'{n:2}  {p:.9f}  {q:.9f}   '+('#'*(1+round(log2(p/floor)) if p else 0)))
