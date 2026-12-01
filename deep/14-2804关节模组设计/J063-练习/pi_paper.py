"""Fictional sampled scalar model, not a motor controller or tuning recipe."""
import cmath
from math import acos, pi, sqrt

A, B = 0.5, 0.5


def step(kp, ki, count, delayed=False):
    if type(count) is not int or count <= 0:
        raise ValueError("positive sample count required")
    y, integrator, buffered = 0.0, 0.0, 0.0
    points = [y]
    for _ in range(count):
        error = 1 - y
        proposed = kp*error + integrator
        y = A*y + B*(buffered if delayed else proposed)
        integrator += ki*error
        buffered = proposed
        points.append(y)
    return points


def characteristic(z, kp, ki, delayed=False):
    if delayed:
        return z*(z-A)*(z-1) + B*(kp*(z-1)+ki)
    return (z-A)*(z-1) + B*(kp*(z-1)+ki)


def response(omega, kp, ki, delayed=False):
    z = cmath.exp(1j*omega)
    denominator = characteristic(z, kp, ki, delayed)
    if abs(denominator) < 1e-12:
        raise ValueError("paper frequency response singular")
    return B*(kp*(z-1)+ki) / denominator


if __name__ == "__main__":
    print("PAPER SCALAR MODEL. No hardware or tuning output.")
    for p in (1, 2, 2.5):
        print("parameter", p, "no buffer", step(p, p/2, 8),
              "buffered", step(p, p/2, 8, True))
    omega = acos(3/4)
    print('normalized no-buffer half-power', omega/(2*pi),
          'linear gain', abs(response(omega, 1, 0.5)), 'limit', 1/sqrt(2))
