from fractions import Fraction as F
from itertools import product


def replay(a, d, cap, targets):
    if len(d) != len(cap) or len(cap) != len(targets) or any(c < 0 for c in cap):
        raise ValueError("invalid fixture")
    x = z = F(0)
    rows = []
    for r,w,c in zip(targets,d,cap):
        e = r-x
        p = e+z
        u = max(-c,min(p,c))
        y = a*x+F(u,2)+w
        zn = z + e/4 + (u-p)/2
        rows.append((x,z,e,p,u,y,zn))
        x,z = y,zn
    return rows


def independent(a,d,cap,targets):
    # Eliminate controller state on each linear branch: only the unbounded
    # request is retained alongside the state.
    x = F(0)
    p = F(targets[0]) if targets else F(0)
    outputs = []
    for j,(w,c) in enumerate(zip(d,cap)):
        u = (1 if p >= 0 else -1) * min(abs(p),c)
        xn = a*x+F(u,2)+w
        outputs.append((p,u,xn))
        if j+1 < len(targets):
            rg = F(targets[j])
            p = (p+u)/2 + F(targets[j+1])-xn-(rg-x)*F(3,4)
        x = xn
    return outputs


def check(actual, expected):
    if actual != expected:
        raise AssertionError((actual,expected))


if __name__ == '__main__':
    cases = {
        "BASE": (F(1,2),[0]*6,[3]*6),
        "DRAG": (F(3,4),[F(-1,4)]*6,[3]*6),
        "PULSE": (F(1,4),[0,0,0,F(1,2),0,0],[3]*6),
        "CLIP": (F(1,2),[0]*6,[1,1,3,3,3,3]),
    }
    # Explicit hand-auditable witnesses are independent of both simulators.
    gold = {
        "BASE": (F(1),F(1,2),F(5,4),F(3,4)),
        "DRAG": (F(3,4),F(1,2),F(19,16),F(13,16)),
        "PULSE": (F(1),F(1,2),F(1),F(3,4)),
        "CLIP": (F(1,2),F(0),F(3,4),F(1,8)),
    }
    for name,(a,d,cap) in cases.items():
        rows = replay(a,d,cap,[2]*6)
        check((rows[0][5],rows[0][6],rows[1][5],rows[1][6]),gold[name])
        check(independent(a,d,cap,[2]*6),[row[3:6] for row in rows])
        print(name, 'after1/2=',*(row[5] for row in rows[:2]),
              'tail=',rows[-1][5],
              'clip ticks=',tuple(j for j,row in enumerate(rows) if row[3]!=row[4]))
    check(replay(F(1,2),[0],[0],[-2])[0], (0,0,-2,-2,0,0,F(1,2)))
    for bad in (([],[0],[2]),([0],[-1],[2])):
        try:
            replay(F(1,2),*bad)
        except ValueError:
            pass
        else:
            raise AssertionError('bad fixture accepted')
    a = F(1,4)
    impulse = replay(a,[0,0,0,F(1,2),0,0],[3]*6,[2]*6)
    no_impulse = replay(a,[0]*6,[3]*6,[2]*6)
    check(impulse[:3],no_impulse[:3])
    check(impulse[3][5]-no_impulse[3][5],F(1,2))
    pos = replay(F(1,2),[0]*6,[1,1,3,3,3,3],[2]*6)
    neg = replay(F(1,2),[0]*6,[1,1,3,3,3,3],[-2]*6)
    check(neg,[tuple(-v for v in row) for row in pos])
    edge = replay(F(1,2),[0],[2],[2])[0]
    check(edge[3:5],(2,2))
    n = 0
    for a, caps, targets, d in product(
        (F(1,4),F(1,2),F(3,4)), product((0,1,3),repeat=3),
        product((-2,0,2),repeat=3), ( (0,0,0), (0,F(1,2),0) )):
        check(independent(a,d,caps,targets),
              [row[3:6] for row in replay(a,d,caps,targets)])
        n += 1
    print("independent 3-row scenarios:",n)
