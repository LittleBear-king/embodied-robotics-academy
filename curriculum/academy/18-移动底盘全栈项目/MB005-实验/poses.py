"""Offline local pose composition, metres/radians, no device IO."""
from math import sin, cos, pi, isclose, atan2

def compose(a,b):
    x,y,t=a
    u,v,w=b
    return x+cos(t)*u-sin(t)*v, y+sin(t)*u+cos(t)*v, t+w

def inverse(a):
    x,y,t=a
    return (-cos(t)*x-sin(t)*y, sin(t)*x-cos(t)*y,-t)

def near(a,b):
    d=a[2]-b[2]
    return all(isclose(x,y,rel_tol=0,abs_tol=1e-9) for x,y in zip(a[:2],b[:2])) and abs(atan2(sin(d),cos(d)))<1e-9

def main():
    e=(0,0,0)
    forward=(1,0,0)
    left=(0,0,pi/2)
    assert near(compose(forward,left),(1,0,pi/2))
    assert near(compose(left,forward),(0,1,pi/2))
    assert not near(compose(forward,left),compose(left,forward))
    assert not near(tuple(x+y for x,y in zip(forward,left)),compose(left,forward))
    a,b,c=(2,-1,pi/2),(1,1,-pi/2),(3,1,pi)
    assert near(compose(compose(a,b),c),compose(a,compose(b,c)))
    assert near(compose(compose(a,b),c),(4,1,pi))
    assert near(compose(a,inverse(a)),e) and near(compose(inverse(a),a),e)
    end=compose(a,b)
    assert near(compose(inverse(a),end),b)
    assert not near(compose(end,inverse(a)),b)
    assert near((0,0,pi),(0,0,-pi))
    half_square=e
    for _ in range(4):
        half_square=compose(compose(half_square,forward),left)
    assert near(half_square,e)
    print("move_then_turn=(1,0,pi/2); turn_then_move=(0,1,pi/2); additive_negative=rejected; relative_order_negative=rejected; associativity/inverse/wrap/square=verified")

if __name__=="__main__":
    main()
