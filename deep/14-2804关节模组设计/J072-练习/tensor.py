"""Synthetic inertia tensor arithmetic, no CAD, model deployment, or devices."""
from fractions import Fraction as F


def transpose(a):
    return tuple(zip(*a))


def mm(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in transpose(b)) for row in a)


def mv(a,v):
    return tuple(sum(x*y for x,y in zip(row,v)) for row in a)


ID=tuple(tuple(F(i==j) for j in range(3)) for i in range(3))
CM=((F(2),0,0),(0,F(3),0),(0,0,F(4)))
ROT=((F(3,5),F(-4,5),0),(F(4,5),F(3,5),0),(0,0,F(1)))
SHIFT=(F(1),F(2),F(0))


def orient(cm, r):
    if (len(r)!=3 or any(len(row)!=3 for row in r) or mm(transpose(r),r)!=ID
            or r[0][0]*(r[1][1]*r[2][2]-r[1][2]*r[2][1])
            -r[0][1]*(r[1][0]*r[2][2]-r[1][2]*r[2][0])
            +r[0][2]*(r[1][0]*r[2][1]-r[1][1]*r[2][0])!=1):
        raise ValueError("proper right-handed orthogonal rotation required")
    if len(cm)!=3 or any(len(row)!=3 for row in cm) or tuple(map(tuple,cm))!=transpose(cm):
        raise ValueError("symmetric 3 by 3 paper tensor required")
    return mm(mm(r,cm),transpose(r))


def at_origin(cm, mass, displacement):
    if mass <= 0 or len(displacement) != 3:
        raise ValueError("positive fictional mass and three-vector required")
    dist2=sum(x*x for x in displacement)
    return tuple(tuple(cm[i][j]+mass*(ID[i][j]*dist2-displacement[i]*displacement[j])
                       for j in range(3)) for i in range(3))


def direct(points):
    return tuple(tuple(sum(m*(sum(x*x for x in p)*ID[i][j]-p[i]*p[j]) for m,p in points)
                       for j in range(3)) for i in range(3))


def cloud():
    weights=(F(5,4),F(3,4),F(1,4))
    return [(F(1,2),(0,0,0))]+[(weights[i],tuple(sign if i==j else 0 for j in range(3)))
                               for i in range(3) for sign in (-1,1)]


if __name__ == '__main__':
    world=orient(CM,ROT)
    origin=at_origin(world,F(5),SHIFT)
    points=[(m,tuple(a+b for a,b in zip(mv(ROT,r),SHIFT))) for m,r in cloud()]
    print("PAPER ONLY, kg m^2")
    print(world, origin, "independent point masses:",direct(points)==origin)
