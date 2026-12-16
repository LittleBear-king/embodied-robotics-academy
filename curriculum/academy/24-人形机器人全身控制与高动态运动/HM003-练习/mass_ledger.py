"""Discrete classroom point-mass bookkeeping; no robot, dynamics, or engine."""
from fractions import Fraction as F

POINTS = ((2, (0, 0, 0)), (1, (3, 0, 0)), (1, (1, 2, 0)))
ORIGIN = (0, 0, 0)
OFFSET = (5, -2, 4)


def require(condition, note):
    if not condition:
        raise RuntimeError(note)


def diff(a, b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def weighted_center(points):
    total = sum(m for m,_ in points)
    return total, tuple(sum(F(m)*p[i] for m,p in points)/total for i in range(3))


def tensor(points, origin):
    return tuple(tuple(sum(m*((sum(t*t for t in d) if i == j else 0) - d[i]*d[j])
                           for m,p in points for d in (diff(p,origin),))
                       for j in range(3)) for i in range(3))


def shift_tensor(core, mass, vector):
    return tuple(tuple(core[i][j]+mass*((sum(t*t for t in vector) if i == j else 0)
                                        -vector[i]*vector[j])
                       for j in range(3)) for i in range(3))


def component_tensor(points, origin):
    result = [0]*6
    for m,p in points:
        x,y,z = diff(p,origin)
        for i,v in enumerate((y*y+z*z, x*x+z*z, x*x+y*y, -x*y, -x*z, -y*z)):
            result[i] += m*v
    xx, yy, zz, xy, xz, yz = result
    return ((xx,xy,xz),(xy,yy,yz),(xz,yz,zz))


def main():
    mass, center = weighted_center(POINTS)
    at_center = tensor(POINTS, center)
    at_origin = tensor(POINTS, ORIGIN)
    require((mass,center) == (4,(1,F(1,2),0)), "mass and center")
    require(at_center == ((3,0,0),(0,6,0),(0,0,9)), "center reference")
    require(at_origin == ((4,-2,0),(-2,10,0),(0,0,14)), "origin reference")
    for ref in (center, ORIGIN, OFFSET):
        require(tensor(POINTS,ref) == component_tensor(POINTS,ref)
                == shift_tensor(at_center,mass,diff(center,ref)), "three cross checks")
    shifted = tuple((m,tuple(a+b for a,b in zip(p,OFFSET,strict=True))) for m,p in POINTS)
    shifted_mass, shifted_center = weighted_center(shifted)
    require(shifted_mass == mass and diff(shifted_center,center) == OFFSET
            and tensor(shifted,shifted_center) == at_center, "joint translation")
    changed = ((1,POINTS[0][1]),(2,POINTS[1][1]),POINTS[2])
    require(weighted_center(changed)[0] == mass and weighted_center(changed)[1] != center,
            "same mass different center")
    print(f"mass={mass} center=" + ",".join(map(str,center)))
    for label, table in (("about_center",at_center),("about_origin",at_origin)):
        print(label+"="+";".join(",".join(map(str,row)) for row in table))
    print("checks=direct_component_parallel_axis,joint_translation,same_mass_not_same_center")


if __name__ == "__main__":
    main()
