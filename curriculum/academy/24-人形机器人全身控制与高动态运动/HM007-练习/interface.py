"""Finite paper-frame and representation checks; no robot, engine, or devices."""
from fractions import Fraction as F

R = ((0, -1, 0), (1, 0, 0), (0, 0, 1))
PAPER = ((1, 2, 0), (3, 3, 0), (5, 4, 0))
ORIGINS = ((3, 0, 0), (4, 2, 0), (5, 4, 0))
Q = (1, 0, 0, 1)


def need(ok, note):
    if not ok:
        raise RuntimeError(note)


def plus(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def minus(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def mat(v):
    return tuple(sum(a*b for a,b in zip(row,v,strict=True)) for row in R)


def qmul(a,b):
    w,x,y,z=a
    s,u,v,t=b
    return (w*s-x*u-y*v-z*t, w*u+x*s+y*t-z*v,
            w*v-x*t+y*s+z*u, w*t+x*v-y*u+z*s)


def sandwich(q,v):
    conj = (q[0],-q[1],-q[2],-q[3])
    result = qmul(qmul(q,(0,*v)),conj)
    return tuple(F(value,sum(x*x for x in q)) for value in result[1:])


def main():
    snapshots = tuple(plus(mat(p),o) for p,o in zip(PAPER,ORIGINS,strict=True))
    local_steps = tuple(minus(PAPER[i+1],PAPER[i]) for i in range(2))
    reference_steps = tuple(minus(snapshots[i+1],snapshots[i]) for i in range(2))
    basis = ((1,0,0),(0,1,0),(0,0,1))
    for p in PAPER+basis:
        need(mat(p) == sandwich(Q,p) == sandwich(tuple(-x for x in Q),p), "pose representation")
    need(snapshots == ((1,1,0),(1,5,0),(1,9,0)), "snapshots")
    for i, local in enumerate(local_steps):
        translated = minus(ORIGINS[i+1],ORIGINS[i])
        need(reference_steps[i] == plus(mat(local),translated), "frame drift")
        need(reference_steps[i] != mat(local), "negative vector-only conversion")
    print("reference_snapshots="+str(snapshots))
    print("local_steps="+str(local_steps)+" reference_steps="+str(reference_steps))
    print("checks=points_vs_vectors,moving_origin,rotation_matrix_vs_quaternion,sign_equivalence")


if __name__ == "__main__":
    main()
