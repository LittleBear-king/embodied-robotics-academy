from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product

N = 10**9
BASE = 1_800_000_000 * N + 999_999_900
# These are teaching association labels, not protocol fields.
ROLES = ("A", "B", "B", "A")
ERAS = ("era-A", "era-B", "era-B", "era-A")
PAIRS = ("forward-7", "forward-7", "return-31", "return-31")


@dataclass(frozen=True)
class Stamp:
    event: int
    sec: int
    ns: int
    role: str
    era: str
    round: str
    pair: str
    carrier: str
    error: int = 0

    def total_ns(self):
        if type(self.sec) is not int or type(self.ns) is not int:
            raise ValueError("noninteger timestamp")
        if self.sec < 0 or not 0 <= self.ns < N or self.error < 0:
            raise ValueError("timestamp format")
        return self.sec*N + self.ns


def assemble(rows, two_step, round_id="round-4"):
    carriers = ("follow-up" if two_step else "embedded", "local", "local", "return-info")
    result = {}
    for row in rows:
        if not 1 <= row.event <= 4 or row.round != round_id:
            raise ValueError("wrong event or round")
        i = row.event - 1
        if (row.role, row.era, row.pair, row.carrier) != (
                ROLES[i], ERAS[i], PAIRS[i], carriers[i]):
            raise ValueError("wrong provenance")
        row.total_ns()
        if row.event in result and result[row.event] != row:
            raise ValueError("conflicting stamp")
        result[row.event] = row
    if set(result) != {1,2,3,4}:
        raise ValueError("missing event")
    return tuple(result[i] for i in range(1,5))


def ledger(rows, two_step=True, extras=(240,180), asymmetry=None):
    stamps = assemble(rows, two_step)
    if min(extras) < 0:
        raise ValueError("negative extra")
    if asymmetry is not None and asymmetry[0] > asymmetry[1]:
        raise ValueError("reversed asymmetry interval")
    a,b,c,d = (t.total_ns() for t in stamps)
    e1,e2,e3,e4 = (t.error for t in stamps)
    if d-a < -(e1+e4) or c-b < -(e2+e3):
        raise ValueError("local order conflict")
    if d-a < e1+e4 or c-b < e2+e3:
        raise ValueError("local order uncertain")
    raw = b-a, d-c
    net = raw[0]-extras[0], raw[1]-extras[1]
    apparent = F(net[0]-net[1],2)
    avg = F(sum(net),2)
    jitter = F(e1+e2+e3+e4,2)
    interval = avg-jitter, avg+jitter
    if interval[1] < 0:
        raise ValueError("negative residual mean throughout interval")
    if asymmetry is None:
        offset = None
    else:
        possible_sum = 2 * interval[1]
        lo, hi = max(asymmetry[0], -possible_sum), min(asymmetry[1], possible_sum)
        if lo > hi:
            raise ValueError("asymmetry incompatible with mean")
        offset = apparent-jitter-F(hi,2), apparent+jitter-F(lo,2)
    return {"raw": raw, "net": net, "round_dwell": (d-a,c-b),
            "mean": interval, "conditional_symmetric": apparent,
            "offset_interval": offset,
            "nonnegative_proved": interval[0] >= 0}


def fixture(relative=(0,760,1080,1540), two_step=True, err=0):
    carriers = ("follow-up" if two_step else "embedded", "local", "local", "return-info")
    return [Stamp(i+1, *divmod(BASE+t,N), ROLES[i], ERAS[i], "round-4", PAIRS[i],
                  carriers[i], err) for i,t in enumerate(relative)]


def main():
    fixed = 0
    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    def invalid(fn, message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message, str(err)
            fixed += 1
        else:
            raise AssertionError("expected rejection")

    rows = fixture()
    r = ledger(rows, asymmetry=(0,0))
    eq([t.ns for t in rows], [999999900, 660, 980, 1440])
    eq(r["raw"], (760,460))
    eq(r["net"], (520,280))
    eq(r["round_dwell"], (1540,320))
    eq(sum(r["raw"]), 1540-320)
    eq(r["mean"], (400,400))
    eq(r["offset_interval"], (120,120))
    eq(r["conditional_symmetric"], 120)
    eq(ledger(rows)["offset_interval"], None)
    eq(ledger(rows, extras=(0,0))["mean"], (610,610))
    eq(ledger(rows, extras=(0,0))["conditional_symmetric"], 150)
    eq(ledger(rows, extras=(240,0))["conditional_symmetric"], 30)
    eq(ledger(rows, extras=(240,0))["mean"], (490,490))
    eq(ledger(fixture(err=2), asymmetry=(-40,40))["offset_interval"], (96,144))
    eq(ledger(fixture(err=2))["mean"], (396,404))
    eq(ledger(fixture(two_step=False), two_step=False, asymmetry=(0,0)), r)
    eq(ledger(rows[::-1]+[rows[0]], asymmetry=(0,0)), r)
    eq(ledger(fixture((0,500,600,300)), extras=(0,0), asymmetry=(0,0))["offset_interval"],
       (400,400))
    eq(ledger(fixture((0,100,150,51)), extras=(0,0))["mean"], (F(1,2),F(1,2)))
    eq(ledger(fixture((0,100,150,51), err=1), extras=(0,0))["nonnegative_proved"], False)
    invalid(lambda: ledger(rows[1:]), "missing event")
    invalid(lambda: ledger(rows+[replace(rows[0],ns=999999901)]), "conflicting stamp")
    invalid(lambda: ledger([replace(rows[0],carrier="notification-arrival")]+rows[1:]),
            "wrong provenance")
    invalid(lambda: ledger([replace(rows[0],era="era-B")]+rows[1:]), "wrong provenance")
    invalid(lambda: ledger(rows[:3]+[replace(rows[3],pair="forward-7")]), "wrong provenance")
    invalid(lambda: ledger([replace(rows[0],round="round-3")]+rows[1:]), "wrong event or round")
    invalid(lambda: ledger([replace(rows[0],ns=N)]+rows[1:]), "timestamp format")
    invalid(lambda: ledger(rows, asymmetry=(801,900)), "asymmetry incompatible with mean")
    invalid(lambda: ledger(rows, extras=(1000,1000)), "negative residual mean throughout interval")
    invalid(lambda: ledger(fixture((0,120,110,20)), extras=(0,0)), "local order conflict")

    variants = 0
    for er1, er2, er3, er4, f, g in product((-2,0,2),(-2,0,2),(-2,0,2),(-2,0,2),
                                           (380,400,420),(380,400,420)):
        unrounded = (0, f+240+120, f+240+320+120, f+240+320+g+180)
        test = fixture(tuple(x+e for x,e in zip(unrounded,(er1,er2,er3,er4))), err=2)
        result = ledger(test, asymmetry=(-40,40))
        lo,hi = result["mean"]
        assert lo <= F(f+g,2) <= hi
        lo,hi = result["offset_interval"]
        assert lo <= 120 <= hi
        variants += 1
    print("SYNTHETIC ONLY; no actual clocks or messages")
    print("raw ns:", r["raw"], "net ns:", r["net"])
    print(f"PASS: {fixed} fixed checks and {variants} unit and error contrasts")


if __name__ == "__main__":
    main()
