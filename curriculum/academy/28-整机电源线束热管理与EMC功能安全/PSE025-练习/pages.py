"""Area of fictional piecewise-linear gallery paper profiles."""
from fractions import Fraction
from itertools import product
import json


def columns(x, top, bottom):
    return sum(
        (b-a) * Fraction((v-u)+(z-y), 2)
        for a,b,v,u,z,y in zip(x,x[1:],top,bottom,top[1:],bottom[1:])
    )


def polygon(x, top, bottom):
    return tuple(zip(x, bottom)) + tuple(reversed(tuple(zip(x, top))))


def signed(vertices):
    return Fraction(sum(x*z-y*w
                        for (x,y),(w,z) in zip(vertices, vertices[1:]+vertices[:1])), 2)


def main():
    cases = (
        ("flat", (0,2), (3,3), (1,1), 4),
        ("triangle", (0,3), (0,2), (0,0), 3),
        ("uneven_columns", (0,2,5), (2,5,2), (1,1,1), Fraction(25,2)),
        ("zero_area", (0,1,2), (0,1,1), (0,1,1), 0),
        ("offset", (4,6), (10,10), (8,8), 4),
        ("same_ends_interior", (0,1,2), (0,2,0), (0,0,0), 2),
    )
    out = {}
    for name, x, top, bottom, expected in cases:
        poly = polygon(x, top, bottom)
        if columns(x, top, bottom) != expected or signed(poly) != expected:
            raise RuntimeError(name)
        if signed(tuple(reversed(poly))) != -expected:
            raise RuntimeError(f"orientation: {name}")
        out[name] = str(expected)
    n = 0
    for low in product(range(-1,2), repeat=3):
        for gap in product(range(3), repeat=3):
            high = tuple(a+b for a,b in zip(low,gap))
            x = (0,1,3)
            if columns(x, high, low) != signed(polygon(x, high, low)):
                raise RuntimeError((low,gap))
            n += 1
    print(json.dumps({"cases":out,"finite_crosscheck":n},sort_keys=True))


if __name__=="__main__":
    main()
