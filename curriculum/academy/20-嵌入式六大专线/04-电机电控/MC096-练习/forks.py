"""Paper residual e=b-v*d, no device, plant, or control I/O."""
from fractions import Fraction
from itertools import product

def solve(rows):
    known = [(v, e) for v, e in rows if e is not None]
    if len({v for v, _ in known}) < 2:
        choices = [(d,b) for d,b in product(range(3),range(-4,5))
                   if all(e == b-v*d for v,e in known)]
        return ("CONFLICT" if not choices else "AMBIGUOUS"), None
    v, e = known[0]
    w, f = next(pair for pair in known if pair[0] != v)
    d = Fraction(e - f, w - v)
    b = e + v*d
    if not (0 <= d <= 2 and -4 <= b <= 4 and
            d.denominator == b.denominator == 1 and
            all(r == b-s*d for s,r in known)):
        return "CONFLICT", None
    return ("BOTH" if b and d else "OFFSET" if b else "DELAY" if d else "ZERO",
            (int(d), int(b)))

fixed = (
    (((1,-2),(-1,2),(0,0)), ("DELAY",(2,0))),
    (((1,-2),(-1,-2),(0,-2)), ("OFFSET",(0,-2))),
    (((1,-1),(-1,3),(0,1)), ("BOTH",(2,1))),
    (((1,0),(-1,0),(0,0)), ("ZERO",(0,0))),
    (((1,-2),(-1,None)), ("AMBIGUOUS",None)),
    (((1,-2),(1,-2)), ("AMBIGUOUS",None)),
    (((1,-2),(1,2)), ("CONFLICT",None)),
    (((1,-2),(-1,2),(0,1)), ("CONFLICT",None)),
    (((1,1),(-1,-1)), ("CONFLICT",None)),
)
def check(actual, expected):
    if actual != expected:
        raise AssertionError((actual,expected))

for rows, expected in fixed:
    check(solve(rows),expected)
    print(rows, expected)

count=0
for values in product(range(-6,7),repeat=3):
    rows=tuple(zip((1,-1,0),values))
    choices=[(d,b) for d,b in product(range(3),range(-4,5))
             if (b-d,b+d,b)==values]
    truth = ("CONFLICT",None)
    if choices:
        (d,b),=choices
        truth = ({(True,True):"BOTH",(True,False):"DELAY",
                  (False,True):"OFFSET",(False,False):"ZERO"}[bool(d),bool(b)],(d,b))
    check(solve(rows),truth)
    count+=1
print(f"PASS {len(fixed)} fixed, {count} independent")
