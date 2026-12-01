"""Independent offline checks for a synthetic planar pose and timed range."""
from math import cos, sin, hypot, isclose

X=(2.0,4.0,0.0)
U=(1.0,-1.0,0.5)

def f(state,t):
    x,y,theta=state
    return hypot(x+cos(theta)-2*t,y+sin(theta))-4-.5*t

def jac(state,t):
    x,y,theta=state
    a,b=x+cos(theta)-2*t,y+sin(theta)
    d=hypot(a,b)
    u,v=a/d,b/d
    return (u,v,-u*sin(theta)+v*cos(theta)), -2*u-.5

def pose(t):
    return 2+t+.25*t*t,4-t,.5*t

def sample(fn,h):
    return (fn(h)-fn(-h))/(2*h)

def assert_near(a,b,tol=1e-9):
    assert isclose(a,b,abs_tol=tol,rel_tol=0),(a,b)

def run():
    assert_near(f(X,0),1)
    j,b=jac(X,0)
    for i,want in enumerate((.6,.8,.8)):
        assert_near(j[i],want)
        def vary(h):
            state=list(X)
            state[i]+=h
            return f(state,0)
        assert_near(sample(vary,1e-5),want)
    assert_near(b,-1.7)
    assert_near(sample(lambda t:f(X,t),1e-5),b)
    print("PASS hand partials and independently frozen-axis samples")
    by_pose=sum(a*v for a,v in zip(j,U,strict=True))
    assert_near(by_pose,.2)
    assert_near(sample(lambda t:f(pose(t),0),1e-5),.2)
    total=by_pose+b
    assert_near(total,-1.5)
    for h in (.02,.01,.005):
        assert abs(sample(lambda t:f(pose(t),t),h)-total)<h*h
    print("PASS simultaneous trajectory derivative and opposite-sign frozen time")
    vn=lambda t: f(pose(t),t)
    hs=[.08,.04,.02,.01]
    er=[abs(vn(h)-vn(0)-h*total) for h in hs]
    assert all(3.8<a/b<4.2 for a,b in zip(er,er[1:]))
    print("PASS total differential one-sided remainder near second order")
    # Two independent decomposition paths: move pose with time frozen, then
    # advance time at the new pose; or advance time first at the old pose.
    h=.01
    x1=pose(h)
    q0=f(X,0)
    q1=f(x1,h)
    pose1,time1=f(x1,0)-q0,q1-f(x1,0)
    time2,pose2=f(X,h)-q0,q1-f(X,h)
    assert_near(pose1+time1,q1-q0)
    assert_near(pose2+time2,q1-q0)
    assert abs(pose1-pose2)>1e-7
    print("PASS finite split path dependence with exact total")
    # milliseconds as numeric argument n; t=n/1000 seconds.
    assert_near(sample(lambda n: f(pose(n/1000),n/1000),.01),-.0015)
    assert_near(sample(lambda n: f(pose(n/1000),0),.01),.0002)
    print("PASS time-base conversion with both channels changing")
    # Reverse physics traversal (reference lab clock also reversed) vs reverse
    # pose while allowing lab clock to keep advancing.
    assert_near(sample(lambda t:f(pose(-t),-t),1e-5),1.5)
    assert_near(sample(lambda t:f(pose(-t),t),1e-5),-1.9)
    wrong=by_pose+2*b
    assert abs(wrong-sample(vn,1e-5))>1
    print("PASS state reversal is not replay reversal; no twice-counted clock")
if __name__=="__main__":
    run()

