"""J077 exact planar paper geometry; no device or physics solver."""
from math import cos, sin, pi, hypot, isfinite

A, B = 2.0, 1.0
CENTER = (2+cos(pi/6), 0.5)
OBSTACLE_RADIUS = .14
LINK_RADIUS = .05


def points(q1, q2):
    if not all(map(isfinite, (q1,q2))):
        raise ValueError("nonfinite pose")
    base = (0.0,0.0)
    elbow = (A*cos(q1),A*sin(q1))
    tip = (elbow[0]+B*cos(q1+q2),elbow[1]+B*sin(q1+q2))
    return base, elbow, tip


def nearest_distance(center, a, b):
    dx,dy = b[0]-a[0],b[1]-a[1]
    frac = ((center[0]-a[0])*dx+(center[1]-a[1])*dy)/(dx*dx+dy*dy)
    clamped = max(0,min(1,frac))
    return hypot(center[0]-a[0]-clamped*dx,center[1]-a[1]-clamped*dy)


def clearance(q1, q2):
    base, elbow, tip = points(q1,q2)
    return min(nearest_distance(CENTER,base,elbow),nearest_distance(CENTER,elbow,tip))-OBSTACLE_RADIUS-LINK_RADIUS


def classify_cell(q1, q2, half1, half2, epsilon=1e-9):
    if not all(map(isfinite,(half1,half2,epsilon))) or min(half1,half2,epsilon)<0:
        raise ValueError("invalid cell extents or tolerance")
    center = clearance(q1,q2)
    variation = (A+B)*half1+B*half2
    lo = center-variation
    if center < -epsilon:
        return "intersection_witness", lo
    if lo > epsilon:
        return "synthetic_cell_clear", lo
    return "unresolved", lo


def projected_torque(q1, q2, fx, fy):
    if not all(map(isfinite,(fx,fy))):
        raise ValueError("nonfinite tip force")
    _, elbow, tip = points(q1,q2)
    # For each hinge, planar cross product r x F, using a named origin.
    return (tip[0]*fy-tip[1]*fx, (tip[0]-elbow[0])*fy-(tip[1]-elbow[1])*fx)


def backdrive_bracket(tau, low, high):
    if not all(map(isfinite,(tau,low,high))) or not 0 <= low <= high:
        raise ValueError("bad fictional breakaway bracket")
    if abs(tau) < low:
        return "paper_below_bracket"
    if abs(tau) > high:
        return "paper_above_bracket"
    return "paper_indeterminate"


if __name__ == "__main__":
    for q1 in (-pi/12,0,pi/12):
        for q2 in (0,pi/6,pi/3):
            print(q1,q2,clearance(q1,q2),classify_cell(q1,q2,.02,.02),
                  projected_torque(q1,q2,0,1))
