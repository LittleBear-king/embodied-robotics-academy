from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def sig(rows):
    h = sha256()
    for row in rows:
        h.update((";".join(str(x) for x in row) + "\n").encode("ascii"))
    return h.hexdigest()


def position(a, b, x, y):
    return (x * x + y * y - a * a - b * b,
            (x - 2*a) ** 2 + y * y - a * a - b * b)


def velocity(a, x, y, u, v, w):
    return (2 * (x*u + y*v), 2 * ((x - 2*a)*(u-w) + y*v))


def geometry():
    for a, b, k, y, u, v, w in product(range(1, 5), range(4), range(-2, 3),
                                        range(-3, 4), range(-1, 2), range(-1, 2), range(-1, 2)):
        x = F(a) + F(k, 2)
        p = position(a, b, x, y)
        d = velocity(a, x, y, u, v, w)
        yield (*p, *d, 8*a*y, int(y > 0)-int(y < 0))


def affine():
    for eps, p, q, k in product((F(1), F(1, 8), F(1, 1024)), range(-5, 6), range(-5, 6), (1, 1000)):
        e = (F(p, 16), F(q, 16))
        r = (e[0], k * eps * e[1])
        n = (r[0], r[1] / k)
        yield (*r, *n, max(map(abs, e)), max(abs(n[0]), abs(n[1]/eps)))


def main():
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=False)
    s = lambda row: list(map(str, row))
    a, b, t = 3, 4, F(1, 8)
    pos = {name: s(position(a, b, *xy)) for name, xy in
           (("upper", (3,4)), ("lower", (3,-4)), ("mid", (3,0)), ("off", (3,F(17,4))))}
    vel = s(velocity(a, F(3), F(4), F(1,2), F(-3,8), F(1)))
    endpoint = s(( (3 + t/2)**2 + (4 - 3*t/8)**2 -25,
                  (3 + t/2 - 6 - t)**2 + (4 - 3*t/8)**2 -25 ))
    drift = s(position(3, 4, 3, 5))
    geom, aff = list(geometry()), list(affine())
    result = dict(schema="Z069-paper-v1", position=pos, velocity=vel, tangent_step=endpoint,
                  still_velocity=s(velocity(3, 3, 5, 0, 0, 0)), drift=drift,
                  geometry_count=len(geom), geometry_digest=sig(geom), affine_count=len(aff),
                  affine_digest=sig(aff), near_tangent=s((F(-1, 10000), F(1, 100), F(1,50))),
                  tiny_scaled_row=s((F(1, 4096), F(1, 4), F(125,512))),
                  normalized_peak=s((F(4,5),F(6,5), F(6,5), F(1,5))),
                  freshness=["missing", "stale", "joined_same_state"])
    (out/"report.json").write_text(json.dumps(result, sort_keys=True, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
