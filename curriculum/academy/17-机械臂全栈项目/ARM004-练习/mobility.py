"""Offline mobility and IK teaching example: SI lengths, radian angles."""
from math import sin, cos, atan2, acos, hypot, pi

def wrap(a):
    return atan2(sin(a),cos(a))

def fk(q,l1=.12,l2=.09):
    a,b,*w=q
    return (l1*cos(a)+l2*cos(a+b),l1*sin(a)+l2*sin(a+b),wrap(a+b+sum(w)))

def ik_xy(x,y,l1=.12,l2=.09):
    r=hypot(x,y)
    if r>l1+l2+1e-12 or r<abs(l1-l2)-1e-12 or r<1e-12:
        return []
    k=(r*r-l1*l1-l2*l2)/(2*l1*l2)
    b=acos(max(-1,min(1,k)))
    elbows=[b] if min(b,pi-b)<1e-7 else [b,-b]
    return [(wrap(atan2(y,x)-atan2(l2*sin(v),l1+l2*cos(v))),v) for v in elbows]

def solve(target, wrist=False, wrist_limit=pi/2):
    x,y,yaw=target
    result=[]
    for q in ik_xy(x,y):
        if yaw is None:
            result.append(q+(0.,) if wrist else q)
        elif wrist:
            w=wrap(yaw-sum(q))
            if abs(w)<=wrist_limit+1e-12:
                result.append(q+(w,))
        elif abs(wrap(yaw-sum(q)))<=1e-9:
            result.append(q)
    return result

def planar_det(q,l1=.12,l2=.09):
    return l1*l2*sin(q[1])

if __name__=='__main__':
    for name,goal,limit in [('自由偏航',(.15,.04,None),pi/2),('固定偏航',(.15,.04,0),pi/2),
                             ('手腕行程窄',(.15,.04,0),.1),('完全展开',(.21,0,0),pi/2)]:
        results=[solve(goal,w,limit) for w in (False,True)]
        print(name,[len(r) for r in results], [round(planar_det(q),6) for q in results[1]])
