"""Paper coordinate transforms only. No controller, device or calibration I/O."""
from math import cos, sin, sqrt, isfinite

ROOT3 = sqrt(3)


def clarke(abc):
    a, b, c = abc
    if not all(isfinite(x) for x in abc):
        raise ValueError("finite paper phase values required")
    if abs(a+b+c) > 1e-10:
        raise ValueError("these paper equations require zero sequence to be absent")
    return ((2*a-b-c)/3, (b-c)/ROOT3)


def park(alpha, beta, angle_rad):
    if not all(isfinite(x) for x in (alpha, beta, angle_rad)):
        raise ValueError("finite paper values and electrical radians required")
    c, s = cos(angle_rad), sin(angle_rad)
    return c*alpha+s*beta, -s*alpha+c*beta


def inverse(d, q, angle_rad):
    c, s = cos(angle_rad), sin(angle_rad)
    alpha, beta = c*d-s*q, s*d+c*q
    return alpha, -alpha/2+ROOT3*beta/2, -alpha/2-ROOT3*beta/2


def paper_torque(d, q):
    # Linear surface-PM simplification, no actual motor constants are used.
    return 1.5 * 2 * 0.1 * q


if __name__ == "__main__":
    from math import pi
    print("SYNTHETIC COORDINATES ONLY")
    for abc, theta in (((0, sqrt(3), -sqrt(3)), 0),
                       ((0, -sqrt(3), sqrt(3)), 0),
                       ((0, sqrt(3), -sqrt(3)), pi),
                       ((-2, 1, 1), pi/2)):
        ab = clarke(abc)
        dq = park(*ab, theta)
        print(abc, theta, ab, dq, paper_torque(*dq))
