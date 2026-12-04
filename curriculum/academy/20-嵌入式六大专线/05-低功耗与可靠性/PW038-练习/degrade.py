"""Synthetic handover ledger, mJ, mW, seconds. No external actions."""
from dataclasses import dataclass
from fractions import Fraction as F
import unittest

@dataclass(frozen=True)
class Mode:
    name:str
    power:tuple | None
    transition:tuple | None
    essential:bool

def decide(energy, reserve, seconds, modes):
    def nonneg(x): return type(x) is int and x>=0
    def check(pair):
        return (type(pair) is tuple and len(pair)==2 and all(map(nonneg,pair))
                and pair[0]<=pair[1])
    if ((energy is not None and not check(energy)) or not nonneg(reserve)
       or not nonneg(seconds) or not seconds or not modes):
        raise ValueError("invalid budget or no scenarios")
    if len({m.name for m in modes})!=len(modes):
        raise ValueError("duplicate mode")
    report=[]
    for m in modes:
        if (not m.name or type(m.essential) is not bool or
           (m.power is not None and (not check(m.power) or not m.power[0])) or
           (m.transition is not None and not check(m.transition))):
            raise ValueError("invalid mode")
        if not m.essential:
            report.append((m.name,"ESSENTIAL_NOT_MET",None))
        elif energy is None or m.power is None or m.transition is None:
            report.append((m.name,"UNMEASURED",None))
        else:
            low=F(max(0,energy[0]-reserve-m.transition[1]),m.power[1])
            high=F(max(0,energy[1]-reserve-m.transition[0]),m.power[0])
            report.append((m.name,"GUARANTEED" if low>=seconds else
                           "IMPOSSIBLE" if high<seconds else "INDETERMINATE",(low,high)))
    selected=next((n for n,s,_ in report if s=="GUARANTEED"),None)
    return selected,tuple(report)

class Cases(unittest.TestCase):
    def test_priority_reserve_and_equal(self):
        modes=[Mode("full",(20,25),(0,0),True),Mode("lower",(10,15),(100,100),True),
               Mode("bypass",(3,4),(0,0),False)]
        p,r=decide((1000,1200),100,50,modes)
        self.assertEqual(p,"lower")
        self.assertEqual(r,(("full","INDETERMINATE",(36,55)),
                            ("lower","GUARANTEED",(F(160,3),100)),
                            ("bypass","ESSENTIAL_NOT_MET",None)))
        self.assertEqual(decide((750,750),0,50,[Mode("edge",(15,15),(0,0),True)])[0],"edge")
        self.assertIsNone(decide((749,749),0,50,[Mode("edge",(15,15),(0,0),True)])[0])
    def test_unknown_and_overdraw(self):
        self.assertEqual(decide(None,10,1,[Mode("A",(1,1),(0,0),True)])[1][0][1],"UNMEASURED")
        self.assertEqual(decide((1,1),10,1,[Mode("A",(1,1),(0,0),True)])[1][0],
                         ("A","IMPOSSIBLE",(0,0)))
    def test_input(self):
        for m in (Mode("zero",(0,1),(0,0),True),Mode("x",(1,1),(1,0),True),
                  Mode("x",(1,1),(0,0),1)):
            with self.assertRaises(ValueError): decide((1,2),0,1,[m])
if __name__=="__main__":
    unittest.main()
