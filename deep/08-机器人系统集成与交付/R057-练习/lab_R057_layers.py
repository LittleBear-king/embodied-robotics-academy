"""Synthetic layered receipts only. No serial, CAN, sockets, controls or probes."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Item:
    ident: str
    bus: int | None
    driver: int | None
    app: int | None


def evaluate(items, through, covered):
    if not set(covered) <= {"bus", "driver", "app"}:
        raise ValueError("unknown standalone coverage")
    out={}
    for e in items:
        stamps=(e.bus,e.driver,e.app)
        values=[s for s in stamps if s is not None]
        if (e.ident in out or any(t<0 or t>through for t in values)
                or any(a>b for a,b in zip(values,values[1:]))):
            raise ValueError("invalid offline chronology or identity")
        if all(s is not None for s in stamps):
            out[e.ident]=("complete",e.app-e.bus)
        else:
            missing=next(i for i,s in enumerate(stamps) if s is None)
            name=("bus","driver","app")[missing]
            later=any(s is not None for s in stamps[missing+1:])
            out[e.ident]=("observer_gap" if later else
                          f"no_{name}_evidence_in_covered_window" if name in covered else
                          f"uncovered_{name}",None)
    return out


def feedback_cost(initial,tuned):
    if len(initial)!=len(tuned) or sorted(x[0] for x in initial)!=sorted(x[0] for x in tuned):
        raise ValueError("not a matched synthetic workload")
    a,b=(dict(x) for x in (initial,tuned))
    if len(a)!=len(initial) or len(b)!=len(tuned) or min((*a.values(),*b.values()))<0:
        raise ValueError("invalid matched values")
    return max(a.values()),max(b.values()),Q(sum(b[k]-v for k,v in a.items()),len(a))


SAMPLE=(Item("A",0,1,2),Item("B",1,None,None),Item("C",2,3,None),
        Item("D",None,None,None),Item("E",3,None,6))


class Tests(unittest.TestCase):
    def test_three_boundaries(self):
        self.assertEqual(evaluate(SAMPLE,8,{"bus","driver","app"}),
                         {"A":("complete",2),"B":("no_driver_evidence_in_covered_window",None),
                          "C":("no_app_evidence_in_covered_window",None),
                          "D":("no_bus_evidence_in_covered_window",None),"E":("observer_gap",None)})

    def test_uncovered_not_missing_in_covered_window(self):
        self.assertEqual(evaluate(SAMPLE,8,{"bus","app"})["B"],("uncovered_driver",None))

    def test_later_witness_not_earlier_physical_failure(self):
        self.assertEqual(evaluate(SAMPLE,8,{"bus","driver","app"})["E"],("observer_gap",None))

    def test_observation_cost_is_not_zero_by_definition(self):
        a=(("A",2),("B",3),("C",2))
        b=(("A",2),("B",4),("C",2))
        self.assertEqual(feedback_cost(a,b),(3,4,Q(1,3)))
        with self.assertRaises(ValueError):
            feedback_cost(a,b[:-1])

    def test_invalid(self):
        for bad in ((Item("X",3,2,5),), (Item("X",1,2,9),), SAMPLE+SAMPLE[:1]):
            with self.assertRaises(ValueError):
                evaluate(bad,8,set())


if __name__=="__main__":
    unittest.main(verbosity=2)
