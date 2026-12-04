from dataclasses import dataclass, replace
from itertools import product

OBSERVER = ("paper-observer", 1)
OUTPUT = ("paper-output", 1)
OLD = ("A", 1)
NEW = ("B", 2)


@dataclass(frozen=True)
class Sample:
    at: int
    selected: tuple[str, int] | None
    value: tuple[int, int] | None
    observer: tuple[str, int] = OBSERVER
    output: tuple[str, int] = OUTPUT
    quality: bool = True
    phase: tuple[int, int] | None = None


@dataclass(frozen=True)
class Step:
    at: int
    amount: tuple[int, int]
    observer: tuple[str, int] = OBSERVER
    output: tuple[str, int] = OUTPUT


@dataclass(frozen=True)
class Edge:
    choice: str
    coverage: str
    monotonic: str = "UNKNOWN"
    budget: str = "UNKNOWN"
    residue: tuple[int, int] | None = None
    correction: str = "UNASSESSED"


def contains(interval, bound=2):
    return -bound <= interval[0] <= interval[1] <= bound


def ordered(interval):
    if interval is not None and interval[0] > interval[1]:
        raise ValueError("reversed evidence interval")


def compare(a, b, steps=()):
    ordered(a.value)
    ordered(b.value)
    if a.selected is None or b.selected is None:
        choice = "UNKNOWN"
    else:
        choice = "SAME" if a.selected == b.selected else "CHANGED"
    if a.observer != b.observer:
        return Edge(choice, "UNCOMPARABLE")
    span = b.at-a.at
    if span <= 0:
        raise ValueError("nonincreasing observation")
    coverage = "COVERED" if span <= 12 else "GAP"
    if coverage != "COVERED" or a.output != b.output or a.value is None or b.value is None:
        return Edge(choice, coverage)
    low = b.value[0]-a.value[1]
    high = b.value[1]-a.value[0]
    monotonic = "NONDECREASING" if low >= 0 else "BACKWARD" if high < 0 else "AMBIGUOUS"
    residual = low-span,high-span
    budget = ("IN_BUDGET" if contains(residual) else
              "OUT_OF_BUDGET" if residual[1] < -2 or residual[0] > 2 else "AMBIGUOUS")
    candidates = {e for e in steps if e.observer == a.observer and e.output == a.output
                  and a.at < e.at <= b.at}
    if not candidates:
        correction = "NO_MATCHING_RECORD"
    elif len(candidates) > 1:
        correction = "MULTIPLE_RECORDS"
    else:
        recorded = next(iter(candidates)).amount
        ordered(recorded)
        correction = ("RECORDED_COMPATIBLE" if max(recorded[0],residual[0]) <=
                      min(recorded[1],residual[1]) else "RECORD_CONFLICT")
    return Edge(choice, coverage, monotonic, budget, residual, correction)


def recovery(rows, selected=NEW):
    last = None
    streak = 0
    result = []
    for row in rows:
        if last is not None and row.observer == last.observer and row.at <= last.at:
            raise ValueError("nonincreasing observation")
        ordered(row.phase)
        ordered(row.value)
        good = (row.selected == selected and row.quality is True and row.value is not None
                and row.phase is not None and contains(row.phase))
        if not good:
            streak = 0
        elif not streak or compare(last,row).budget != "IN_BUDGET":
            streak = 1
        else:
            streak += 1
        result.append((row.at, streak, streak >= 3))
        last = row
    return result


def main():
    fixed = 0

    def eq(got,want):
        nonlocal fixed
        assert got == want, (got,want)
        fixed += 1

    def invalid(fn, message):
        nonlocal fixed
        try:
            fn()
        except ValueError as err:
            assert str(err) == message
            fixed += 1
        else:
            raise AssertionError("expected invalid input")

    a = Sample(0, OLD, (100,100))
    b = Sample(10,NEW,(110,110),phase=(-1,1))
    painless = compare(a,b)
    eq(painless,Edge("CHANGED","COVERED","NONDECREASING","IN_BUDGET",(0,0),"NO_MATCHING_RECORD"))
    surge = replace(b, selected=OLD, value=(140,140))
    record = Step(6,(30,30))
    eq(compare(a,surge,[record]),Edge("SAME","COVERED","NONDECREASING","OUT_OF_BUDGET",
                                     (30,30),"RECORDED_COMPATIBLE"))
    eq(compare(a,surge).correction,"NO_MATCHING_RECORD")
    eq(compare(a,surge,[replace(record,amount=(12,12))]).correction,"RECORD_CONFLICT")
    eq(compare(a,surge,[replace(record,at=0)]).correction,"NO_MATCHING_RECORD")
    eq(compare(a,surge,[replace(record,at=10)]).correction,"RECORDED_COMPATIBLE")
    eq(compare(a,surge,[replace(record,output=("paper-output",2))]).correction,"NO_MATCHING_RECORD")
    eq(compare(a,surge,[record,record]).correction,"RECORDED_COMPATIBLE")
    eq(compare(a,surge,[record,replace(record,at=7)]).correction,"MULTIPLE_RECORDS")
    eq(compare(a,surge,[replace(record,amount=(29,32))]).correction,"RECORDED_COMPATIBLE")
    eq(compare(a,replace(b,value=(106,106))).monotonic,"NONDECREASING")
    eq(compare(a,replace(b,value=(106,106))).residue,(-4,-4))
    eq(compare(a,replace(b,value=(95,95))).monotonic,"BACKWARD")
    uncertain = compare(replace(a,value=(100,101)),replace(b,value=(110,114)))
    eq((uncertain.monotonic,uncertain.budget,uncertain.residue),
       ("NONDECREASING","AMBIGUOUS",(-1,4)))
    eq(compare(a,replace(b,value=(112,112))).budget,"IN_BUDGET")
    eq(compare(a,replace(b,value=(113,113))).budget,"OUT_OF_BUDGET")
    eq(compare(a,replace(b,at=30,value=(130,130)),[record]),Edge("CHANGED","GAP"))
    eq(compare(a,replace(b,output=("paper-output",2))),Edge("CHANGED","COVERED"))
    eq(compare(a,replace(b,observer=("paper-observer",2))),Edge("CHANGED","UNCOMPARABLE"))
    eq(compare(a,replace(b,selected=None)).choice,"UNKNOWN")
    eq(compare(a,replace(b,value=None)),Edge("CHANGED","COVERED"))
    eq(compare(a,replace(b,at=12,value=(112,112))).coverage,"COVERED")
    eq(compare(a,replace(b,at=13,value=(113,113))).coverage,"GAP")
    invalid(lambda: compare(a,replace(b,at=0)),"nonincreasing observation")
    invalid(lambda: compare(a,replace(b,value=(111,110))),"reversed evidence interval")

    c = replace(b,at=20,value=(120,120))
    d = replace(b,at=30,value=(130,130))
    e = replace(b,at=40,value=(140,140))
    f = replace(b,at=50,value=(150,150))
    invalid(lambda: recovery([a,a]),"nonincreasing observation")
    eq(recovery([a,b,c,d]),[(0,0,False),(10,1,False),(20,2,False),(30,3,True)])
    eq(recovery([a,b,replace(c,phase=(-3,1)),d,e,f])[-3:],
       [(30,1,False),(40,2,False),(50,3,True)])
    eq(recovery([a,b,c,replace(d,at=33,value=(133,133))])[-1],(33,1,False))
    eq(recovery([a,b,c,replace(d,quality=False)])[-1],(30,0,False))
    eq(recovery([a,b,c,replace(d,output=("paper-output",2))])[-1],(30,1,False))

    grid = 0
    for alo, aw, blo, bw, span in product(range(-2,3),range(3),range(-2,5),range(3),(1,2,4,12,13)):
        av = alo,alo+aw
        bv = blo,blo+bw
        edge = compare(replace(a,value=av),replace(b,at=span,value=bv))
        if span <= 12:
            ds = {y-x for x in range(av[0],av[1]+1) for y in range(bv[0],bv[1]+1)}
            allowed = set(range(span-2,span+3))
            expect = "IN_BUDGET" if ds <= allowed else "OUT_OF_BUDGET" if not ds & allowed else "AMBIGUOUS"
            expect_mono = "NONDECREASING" if min(ds)>=0 else "BACKWARD" if max(ds)<0 else "AMBIGUOUS"
            assert (edge.budget,edge.monotonic) == (expect,expect_mono)
        else:
            assert edge.coverage == "GAP" and edge.budget == "UNKNOWN"
        grid += 1
    print("SYNTHETIC ONLY; no actual clock, device, or network access")
    print(f"PASS: {fixed} fixed checks and {grid} continuity contrasts")


if __name__ == "__main__":
    main()
