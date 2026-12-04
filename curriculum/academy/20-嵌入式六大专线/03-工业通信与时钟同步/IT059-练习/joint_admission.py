from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product


@dataclass(frozen=True)
class Datum:
    key: tuple[str, int, int]
    consumer_era: str
    source_stamp: F | None
    observed_again: F | None = None


@dataclass(frozen=True)
class Certificate:
    scope: tuple[str, int, str]
    start: F
    end: F
    shift: F
    radius: F


@dataclass(frozen=True)
class Verdict:
    sync: str
    freshness: str
    age: tuple[F, F] | None = None

    @property
    def admitted(self):
        return (self.sync,self.freshness) == ("SYNC_OK","FRESH")


def gate(datum, expected, cert, now, extra_use=F(0), sync_limit=F(2), ttl=F(10)):
    if min(extra_use,sync_limit,ttl) < 0:
        raise ValueError("negative policy")
    if datum.key != expected:
        return Verdict("UNASSESSED","WRONG_SAMPLE")
    if cert is None:
        return Verdict("NO_CERTIFICATE","UNKNOWN_AGE")
    if cert.start > cert.end or cert.radius < 0:
        raise ValueError("bad certificate")
    if cert.scope != (*datum.key[:2],datum.consumer_era):
        return Verdict("WRONG_CERTIFICATE_SCOPE","UNKNOWN_AGE")
    if now < cert.start or now + extra_use > cert.end:
        return Verdict("CERTIFICATE_TIME_GAP","UNKNOWN_AGE")
    sync = "SYNC_OK" if cert.radius <= sync_limit else "SYNC_NOT_GUARANTEED"
    if datum.source_stamp is None:
        return Verdict(sync,"MISSING_SOURCE_TIME")
    nominal = datum.source_stamp + cert.shift
    capture = nominal-cert.radius,nominal+cert.radius
    if capture[0] < cert.start or capture[1] > cert.end:
        return Verdict("CERTIFICATE_TIME_GAP","UNKNOWN_AGE")
    # Causality is checked at the start of actual use, not only at its end.
    age = now-capture[1], now+extra_use-capture[0]
    lo,hi = age
    first_hi = hi-extra_use
    fresh = ("FUTURE" if first_hi < 0 else "STALE" if lo+extra_use > ttl else
             "FRESH" if lo >= 0 and hi <= ttl else "AGE_UNCERTAIN")
    return Verdict(sync,fresh,age)


def main():
    fixed = 0
    def eq(got,want):
        nonlocal fixed
        assert got == want, (got,want)
        fixed += 1

    def invalid(fn,message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message, str(err)
            fixed += 1
        else:
            raise AssertionError("expected invalid evidence")

    k = ("joint",4,12)
    d = Datum(k,"sink-2",F(95),F(99))
    c = Certificate(("joint",4,"sink-2"),F(0),F(200),F(0),F(1,4))
    expected = Verdict("SYNC_OK","FRESH",(F(19,4),F(21,4)))
    eq(gate(d,k,c,F(100)),expected)
    eq(gate(replace(d,observed_again=F(100)),k,c,F(100)),expected)
    eq(gate(d,k,replace(c,radius=F(4)),F(100)),
       Verdict("SYNC_NOT_GUARANTEED","FRESH",(1,9)))
    eq(gate(d,k,c,F(106)),Verdict("SYNC_OK","STALE",(F(43,4),F(45,4))))
    eq(gate(d,k,c,F(105)).freshness,"AGE_UNCERTAIN")
    eq(gate(d,k,c,F(94)).freshness,"FUTURE")
    eq(gate(d,k,c,F(95)).freshness,"AGE_UNCERTAIN")
    eq(gate(d,k,replace(c,radius=F(2)),F(103)),
       Verdict("SYNC_OK","FRESH",(6,10)))
    eq(gate(d,k,replace(c,radius=F(0)),F(95)).age,(0,0))
    eq(gate(d,k,c,F(100),F(5)).freshness,"AGE_UNCERTAIN")
    eq(gate(d,k,c,F(100),F(6)).freshness,"STALE")
    eq(gate(d,k,replace(c,end=F(110)),F(100),F(10)).sync,"SYNC_OK")
    eq(gate(d,k,replace(c,end=F(110)),F(100),F(11)).sync,"CERTIFICATE_TIME_GAP")
    eq(gate(d,k,replace(c,start=F(95)),F(100)).sync,"CERTIFICATE_TIME_GAP")
    eq(gate(d,k,None,F(100)),Verdict("NO_CERTIFICATE","UNKNOWN_AGE"))
    eq(gate(replace(d,consumer_era="sink-1"),k,c,F(100)).sync,"WRONG_CERTIFICATE_SCOPE")
    eq(gate(d,("joint",4,13),c,F(100)).freshness,"WRONG_SAMPLE")
    eq(gate(d,k,replace(c,scope=("joint",3,"sink-2")),F(100)).sync,"WRONG_CERTIFICATE_SCOPE")
    eq(gate(replace(d,source_stamp=None),k,c,F(100)).freshness,"MISSING_SOURCE_TIME")
    eq(gate(replace(d,source_stamp=F(-905)),k,replace(c,shift=F(1000)),F(100)),expected)
    invalid(lambda: gate(d,k,c,F(100),F(-1)),"negative policy")
    invalid(lambda: gate(d,k,replace(c,radius=F(-1)),F(100)),"bad certificate")
    invalid(lambda: gate(d,k,replace(c,start=F(201)),F(100)),"bad certificate")

    batch = [(c,F(100))]*18 + [(replace(c,radius=F(4)),F(100)),(c,F(106))]
    eq(sum(p.radius for p,_ in batch)/len(batch),F(7,16))
    unique = [replace(d,key=("joint",4,12+i)) for i in range(len(batch))]
    eq(sum(gate(x,x.key,p,now).admitted for x,(p,now) in zip(unique,batch)),18)
    eq(sum(now-d.source_stamp for _,now in batch)/len(batch),F(53,10))
    alternative = replace(c,radius=F(7,16))
    eq(sum(gate(x,x.key,alternative,F(1003,10)).admitted for x in unique),20)

    comparisons = 0
    for nominal_age, rad, lead, budget, ttl in product(
            range(-3,15),range(5),range(4),range(4),range(0,13,2)):
        row = replace(d,source_stamp=F(100-nominal_age))
        profile = replace(c,radius=F(rad))
        result = gate(row,k,profile,F(100),F(lead),F(budget),F(ttl))
        possible_start = {nominal_age-e for e in range(-rad,rad+1)}
        possible_end = {a+lead for a in possible_start}
        exact = (rad <= budget and all(a>=0 for a in possible_start)
                 and all(a<=ttl for a in possible_end))
        assert result.admitted == exact,(row,profile,result)
        comparisons += 1
    print("SYNTHETIC ONLY; no real devices, clocks, or network")
    print("mean certified radius 7/16; admitted 18/20")
    print(f"PASS: {fixed} fixed checks and {comparisons} joint gate contrasts")


if __name__ == "__main__":
    main()
