from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Row:
    due: int
    start: int | None
    finish: int | None
    status: str


def simulate(period, costs, delays, *, policy, horizon, anchor=0):
    costs, delays = tuple(costs), tuple(delays)
    if (type(period) is not int or period <= 0 or type(anchor) is not int
            or type(horizon) is not int or horizon < anchor
            or len(costs)!=len(delays) or not costs
            or any(type(t) is not int or t<0 for t in costs+delays)
            or policy not in ("relative","skip","catch")):
        raise ValueError("invalid scenario")
    free = planned = anchor
    rows=[]
    for k,(cost,delay) in enumerate(zip(costs,delays)):
        due=anchor+k*period
        if due >= horizon:
            rows.append(Row(due,None,None,"not-due"))
            continue
        wake=max(free,planned if policy=="relative" else due)+delay
        if wake >= horizon:
            free=wake  # An unseen decision still blocks the serial decision cursor.
            rows.append(Row(due,None,None,"unobserved"))
            continue
        if policy=="skip" and wake >= due+period:
            rows.append(Row(due,None,None,"skipped"))
            free=wake
            continue
        finish=wake+cost
        status=("running-at-cut" if finish>=horizon else
                "met" if finish<=due+period else "late")
        rows.append(Row(due,wake,finish if finish<horizon else None,status))
        free=finish
        if policy=="relative":
            planned=finish+period
    return rows


class Tests(unittest.TestCase):
    def test_ten_late_starts(self):
        args=(10,[2]*10,[1]*10)
        a=simulate(*args,policy="relative",horizon=200)
        b=simulate(*args,policy="catch",horizon=200)
        self.assertEqual([r.start-r.due for r in a],list(range(1,29,3)))
        self.assertEqual([r.start-r.due for r in b],[1]*10)
        self.assertEqual(b,simulate(*args,policy="skip",horizon=200))

    def test_skip_or_catch(self):
        for rule,status in (("skip","skipped"),("catch","late")):
            rows=simulate(10,[23,2,2,2],[0]*4,policy=rule,horizon=40)
            self.assertEqual((rows[1].status,rows[2].start,rows[3].start),
                             (status,23 if rule=="skip" else 25,30))
        rows=simulate(10,[20,0],[0,0],policy="skip",horizon=30)
        self.assertEqual(rows[1].status,"skipped")

    def test_cut_and_validation(self):
        self.assertEqual([r.status for r in simulate(10,[20,0,0],[0]*3,
                                                    policy="skip",horizon=20)],
                         ["running-at-cut","unobserved","not-due"])
        self.assertEqual(simulate(10,[10],[0],policy="catch",horizon=11)[0].status,"met")
        rows=simulate(5,[1,1],[11,0],policy="catch",horizon=10)
        self.assertEqual([r.status for r in rows],["unobserved","unobserved"])
        with self.assertRaises(ValueError):
            simulate(0,[1],[0],policy="catch",horizon=10)


if __name__=="__main__":
    unittest.main(verbosity=2)
