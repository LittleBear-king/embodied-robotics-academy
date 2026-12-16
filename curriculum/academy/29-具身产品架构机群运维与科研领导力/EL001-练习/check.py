from fractions import Fraction
from itertools import product

LIMIT = 6
TARGET = Fraction(4, 5)

def by_task(roster, transcript):
    book = {}
    if len(roster) != len(set(roster)) or not roster:
        raise ValueError("roster must be unique and nonempty")
    for key, elapsed, exact, mixed in transcript:
        if key not in roster or key in book:
            raise ValueError("unexpected or duplicate key")
        if type(elapsed) is not int or elapsed < 0:
            raise ValueError("elapsed must be a nonnegative integer")
        if type(exact) is not bool or type(mixed) is not bool:
            raise ValueError("result flags must be Boolean")
        book[key] = (elapsed, exact, mixed)
    states = {}
    for target in roster:
        if target not in book:
            states[target] = "unknown"
        else:
            elapsed, exact, mixed = book[target]
            states[target] = "success" if elapsed <= LIMIT and exact and not mixed else "failure"
    return states, any(mixed for _,_,mixed in book.values())

def decision(roster, transcript):
    states, veto = by_task(roster, transcript)
    n = len(states)
    success = sum(x == "success" for x in states.values())
    m = sum(x == "unknown" for x in states.values())
    low, high = Fraction(success,n), Fraction(success+m,n)
    label = ("blocked-mismatch" if veto else
             "not-met" if high < TARGET else
             "insufficient-evidence" if m else
             "met-for-this-paper-case")
    return label, (low,high)

def require(label, got, expected):
    if got != expected:
        raise AssertionError(f"{label}: {got!r} vs {expected!r}")
    print(f"{label}: {got}")

def run():
    roster = [f"k{i}" for i in range(10)]
    good = [(k,6,True,False) for k in roster[:8]]
    complete = good + [(roster[8],7,True,False), (roster[9],2,False,False)]
    require("conjunction and inclusive deadline", decision(roster,complete),
            ("met-for-this-paper-case",(TARGET,TARGET)))
    require("incomplete fails evidence gate, not necessarily the numerical target",
            decision(roster,good), ("insufficient-evidence",(TARGET,Fraction(1))))
    worlds = [Fraction(8+sum(bits),10) for bits in product((0,1), repeat=2)]
    require("independent enumeration of numerical bounds", (min(worlds),max(worlds)),
            decision(roster,good)[1])
    unsafe = good + [(roster[8],1,True,True), (roster[9],2,False,False)]
    require("hard mismatch gate defeats same ratio", decision(roster,unsafe),
            ("blocked-mismatch",(TARGET,TARGET)))
    just_below = complete[:7] + [(roster[7],7,True,False)] + complete[8:]
    require("threshold just missed", decision(roster,just_below),
            ("not-met",(Fraction(7,10),Fraction(7,10))))
    require("permuted evidence", decision(roster,complete[::-1]), decision(roster,complete))
    for variant, label in [(complete+[complete[0]], "duplicate"),
                           (complete+[("alien",1,True,False)], "outsider")]:
        try:
            decision(roster,variant)
        except ValueError as exc:
            require(label,str(exc),"unexpected or duplicate key")
        else:
            raise AssertionError(f"{label}: accepted bad transcript")
    require("time boundary witnesses",
            (by_task(["x"],[("x",6,True,False)])[0]["x"],
             by_task(["x"],[("x",7,True,False)])[0]["x"]), ("success","failure"))
    require("accurate but time stalled", by_task(["x"],[("x",8,True,False)])[0]["x"], "failure")
    require("fast but wrong", by_task(["x"],[("x",1,False,False)])[0]["x"], "failure")

if __name__ == "__main__":
    run()
