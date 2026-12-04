from fractions import Fraction
from pathlib import Path
import json

FIELDS = dict(rbps="rbytes", wbps="wbytes", riops="rios", wiops="wios")


def ceiling(chain, metric):
    if metric not in FIELDS or not chain:
        raise ValueError("invalid axis or empty chain")
    finite = []
    for value in chain:
        if type(value) is int and value > 0:
            finite.append(value)
        elif value not in (None, "max"):
            raise ValueError("invalid synthetic limit")
    upper = min(finite, default=None)
    if None in chain:
        return ("UNKNOWN", upper)
    return ("FINITE" if finite else "NO_FINITE_IN_CHAIN", upper)


def stage(left, right, field):
    identity = ("boot", "group", "device", "generation", "schema")
    if any(not left.get(k) or not right.get(k) or left[k] != right[k] for k in identity):
        return ("IDENTITY", None, None)
    a, b = left.get(field), right.get(field)
    if type(a) is not int or type(b) is not int or min(a, b) < 0:
        return ("FIELD", None, None)
    t, u = left.get("t"), right.get("t")
    if type(t) is not int or type(u) is not int or t >= u:
        return ("TIME", None, None)
    if b < a:
        return ("REGRESSION", None, None)
    return ("OK", b - a, str(Fraction(1000 * (b - a), u - t)))


def booking():
    data = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    rows = []
    for name, axis, chain, expected in data["ceilings"]:
        rows.append((name, list(ceiling(chain, axis)), expected))
    for name, l, r, axis, expected in data["intervals"]:
        points = data["points"]
        def read(key):
            return {**data["identity"], **points[key]}
        rows.append((name, list(stage(read(l), read(r), FIELDS[axis])), expected))
    return rows


if __name__ == "__main__":
    rows = booking()
    for name, actual, expected in rows:
        print(name, *actual, "PASS" if actual == expected else "FAIL")
    raise SystemExit(any(actual != expected for _, actual, expected in rows))
