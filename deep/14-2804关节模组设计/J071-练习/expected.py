"""Independent synthetic reference, no FreeCAD dependency."""
from math import sqrt

ANCHOR=(2,3,4)
FORWARD=(2,6,8)
AXIS=(0,.6,.8)
ROLES={"base":"fixed_reference", "pin":"rigid_output", "cap":"rigid_output"}


def orient(axis, witness_delta):
    n=sqrt(sum(x*x for x in axis))
    if n <= 1e-12:
        raise ValueError("no geometric line direction")
    unit=tuple(x/n for x in axis)
    projection=sum(x*y for x,y in zip(unit,witness_delta))
    if abs(projection) <= 1e-9:
        raise ValueError("sign witness cannot orient this axis")
    return tuple(x if projection>0 else -x for x in unit)
