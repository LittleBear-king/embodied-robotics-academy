"""Paper symbols, not hardware settings."""
from itertools import product

OFF,ON=0,1

def scan(xs,initial,d,u):
    state=initial
    out=[]
    for x in xs:
        if state==ON and x<=d:
            state=OFF
        elif state==OFF and x>=u:
            state=ON
        out.append(state)
    return tuple(out)

def oracle(xs,initial,d,u):
    out=[]
    for i in range(len(xs)):
        last=next((v for v in reversed(xs[:i+1]) if v<=d or v>=u),None)
        out.append(initial if last is None else int(last>=u))
    return tuple(out)

def simple(xs):
    return tuple(int(x>2) for x in xs)

def changes(initial,xs):
    return sum(a!=b for a,b in zip((initial,*xs),xs))

def main():
    anchors=[
        ((),ON,()),
        ((2,3,2,3,2,3),ON,(0,0,0,0,0,0)),
        ((2,3,2,3,2,3),OFF,(0,0,0,0,0,0)),
        ((3,3),ON,(1,1)),
        ((3,3),OFF,(0,0)),
        ((2,4,2,4),ON,(0,1,0,1)),
        ((3,4,3,2,3),OFF,(0,1,1,0,0)),
        ((4,2,4),OFF,(1,0,1)),
    ]
    for xs,initial,want in anchors:
        if scan(xs,initial,2,4)!=want or oracle(xs,initial,2,4)!=want:
            raise RuntimeError((xs,initial))
    if changes(ON,simple(anchors[1][0]))!=6 or changes(ON,anchors[1][2])!=1:
        raise RuntimeError('count anchor')
    checks=0
    for n in range(7):
        for xs in product(range(1,6),repeat=n):
            for state,d,u in product((OFF,ON),(1,2),(3,4)):
                if scan(xs,state,d,u)!=oracle(xs,state,d,u):
                    raise RuntimeError((xs,state,d,u))
                checks+=1
    print(f'anchors={len(anchors)} checks={checks} single_changes=6 two_changes=1 no_io=true')
if __name__=='__main__':
    main()
