"""Toy decision matrix. Nothing is a device, real tolerance, or rating."""
from dataclasses import dataclass,replace
import unittest


@dataclass(frozen=True)
class Spec:
    travel_min: int=70
    swept_min: int=3
    distal_max: int=9


@dataclass(frozen=True)
class Option:
    name: str
    travel: int | None
    swept: int | None
    distal: int | None
    entries: int


def screen(o,s=Spec()):
    rules=(("travel",o.travel, s.travel_min, lambda x,y:x>=y),
           ("swept",o.swept,s.swept_min,lambda x,y:x>=y),
           ("distal",o.distal,s.distal_max,lambda x,y:x<=y))
    failed=tuple(k for k,v,t,ok in rules if v is not None and not ok(v,t))
    unknown=tuple(k for k,v,t,_ in rules if v is None)
    return ("reject" if failed else "pending" if unknown else "eligible",
            failed,unknown)


def shortlist(options,s=Spec()):
    return tuple(o.name for o in sorted(options,key=lambda o:o.entries) if screen(o,s)[0]=="eligible")


OPTIONS=(Option("direct",80,5,12,1),Option("link",75,4,8,3),Option("remote",83,2,6,4))


class Checks(unittest.TestCase):
    def test_independent_veto(self):
        d,l,r=OPTIONS
        self.assertEqual(screen(d),("reject",("distal",),()))
        self.assertEqual(screen(r),("reject",("swept",),()))
        self.assertEqual(screen(l),("eligible",(),()))
        self.assertEqual(shortlist(OPTIONS),("link",))

    def test_unknown_not_score_or_pass(self):
        self.assertEqual(screen(replace(OPTIONS[1],swept=None)),("pending",(),("swept",)))
        self.assertEqual(shortlist((replace(OPTIONS[1],swept=None),)),())
        self.assertEqual(screen(replace(OPTIONS[0],swept=None)),("reject",("distal",),("swept",)))

    def test_requirement_change_not_hardware_fix(self):
        self.assertEqual(shortlist(OPTIONS,Spec(distal_max=12)),("direct","link"))
        self.assertEqual(shortlist(OPTIONS,Spec(swept_min=2)),("link","remote"))

    def test_boundary_and_ranking(self):
        edge=Option("edge",70,3,9,20)
        self.assertEqual(screen(edge),("eligible",(),()))
        self.assertEqual(shortlist((*OPTIONS,edge)),("link","edge"))

    def test_hard_gate_not_compensation(self):
        fast_and_light=Option("fast-and-light",1000,2,0,0)
        self.assertEqual(screen(fast_and_light)[1],("swept",))
        self.assertEqual(shortlist((fast_and_light,*OPTIONS)),("link",))


if __name__=="__main__":
    unittest.main(verbosity=2)
