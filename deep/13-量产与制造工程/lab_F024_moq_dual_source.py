from dataclasses import dataclass, replace
from itertools import product


@dataclass(frozen=True)
class Source:
    minimum: int
    multiple: int
    capacity: int
    unit_cost: int
    setup: int


A = Source(60, 20, 160, 20, 180)
B = Source(40, 10, 120, 24, 100)
SCENARIOS = ((45, 2), (100, 5), (185, 3))
INITIAL = 10
EXCESS, SHORTAGE = 3, 70


@dataclass(frozen=True)
class Outcome:
    excess: int
    shortage: int
    total: int


@dataclass(frozen=True)
class Plan:
    mix: tuple
    outcome: Outcome


def quantities(s):
    if min(s.minimum, s.multiple) <= 0 or s.capacity < 0:
        raise ValueError("invalid lot constraints")
    return (0,) + tuple(range(((s.minimum+s.multiple-1)//s.multiple)*s.multiple,
                              s.capacity+1, s.multiple))


def evaluate(d, a, b, a_arrives=True, b_arrives=True, *, A_=A, B_=B):
    if d < 0 or a not in quantities(A_) or b not in quantities(B_):
        raise ValueError("invalid demand or order")
    supply = INITIAL + a*a_arrives + b*b_arrives
    x, z = max(0, supply-d), max(0, d-supply)
    buy = a*A_.unit_cost + b*B_.unit_cost + A_.setup*bool(a) + B_.setup*bool(b)
    return Outcome(x, z, buy + EXCESS*x + SHORTAGE*z)


def best(d, *, A_=A, B_=B, dual=False):
    plans = (Plan((a,b),evaluate(d,a,b,A_=A_,B_=B_))
             for a,b in product(quantities(A_), quantities(B_))
             if not dual or (a and b))
    return min(plans, key=lambda p:(p.outcome.total,p.outcome.shortage,sum(p.mix),p.mix),
               default=None)


def expected(a,b):
    # Integer weighted sum; divide by the sum of scenario weights (10).
    return sum(w*evaluate(d,a,b).total for d,w in SCENARIOS)


def print_table():
    for minimum in (40, 55, 80):
        altered = replace(B, minimum=minimum)
        for d,_ in SCENARIOS:
            p=best(d,B_=altered)
            dual=best(d,B_=altered,dual=True)
            print(f"B_MOQ={minimum:2} demand={d:3} open={p.mix} {p.outcome} dual={dual.mix} {dual.outcome}")
    choices = product(quantities(A),quantities(B))
    pairs=list(choices)
    one=min(pairs,key=lambda pair:(expected(*pair),pair))
    two=min((p for p in pairs if all(p)),key=lambda pair:(expected(*pair),pair))
    print("FIXED, costs are tenfold:", one, expected(*one), two, expected(*two))
    for p in ((100,0),(60,40),(140,40)):
        print("OUTAGE at base",p,[evaluate(100,*p,*s) for s in ((1,1),(0,1),(1,0),(0,0))])


def test():
    assert quantities(A) == (0, 60, 80, 100, 120, 140, 160)
    assert quantities(replace(B, minimum=55)) == (0, 60, 70, 80, 90, 100, 110, 120)
    assert quantities(replace(B, minimum=130)) == (0,)
    assert evaluate(45,0,40) == Outcome(5,0,1075)
    assert evaluate(100,60,40) == Outcome(10,0,2470)
    assert evaluate(185,160,0) == Outcome(0,15,4430)
    assert evaluate(100,60,40,False,True) == Outcome(0,50,5940)
    assert evaluate(100,60,40,False,False) == Outcome(0,90,8740)
    assert best(45).mix == (0,40)
    assert best(100).mix == (100,0)
    assert best(185).mix == (140,40)
    assert best(185,B_=replace(B, minimum=80)).mix == (100,80)
    assert best(185,B_=replace(B, capacity=30)).mix == (160,0)
    assert best(100,dual=True).mix == (60,40)
    assert best(100,B_=replace(B,minimum=80),dual=True).mix == (60,80)
    assert best(100,B_=replace(B,capacity=30),dual=True) is None
    assert expected(100,0) == 38090
    assert expected(60,40) == 40690
    print("PASS | discrete lots, shortage, outage, high demand, sensitivity, expected cost")


if __name__ == "__main__":
    test()
    print_table()
