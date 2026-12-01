"""Fictional joint data bookkeeping, never instructions to operate or tune hardware."""
from dataclasses import dataclass,replace
from fractions import Fraction as Q
import sys
import unittest

@dataclass(frozen=True)
class Edge:
    tick:int
    input_tick:int
    out_tick:int
    stamp_out:int

UP=(Edge(0,0,0,0),Edge(1,1,0,1),Edge(2,2,0,2),Edge(3,3,1,3))
DOWN=(Edge(8,8,6,8),Edge(9,7,6,9),Edge(10,6,6,10),Edge(11,5,5,11))

def first_change_band(trace, sign):
    if len(trace)<2 or sign not in (-1,1): raise ValueError("bad paper direction or trace")
    if any(r.tick!=r.stamp_out for r in trace) or any(a.tick>=b.tick for a,b in zip(trace,trace[1:])):
        raise ValueError("unpaired toy observation")
    if any(sign*(b.input_tick-a.input_tick)<=0 for a,b in zip(trace,trace[1:])):
        raise ValueError("branch not monotone")
    origin=trace[0]
    for prev,r in zip(trace,trace[1:]):
        if r.out_tick!=origin.out_tick:
            if sign*(r.out_tick-origin.out_tick)<0: raise ValueError("output moves opposite to paper branch")
            return abs(prev.input_tick-origin.input_tick),abs(r.input_tick-origin.input_tick)
    return None

def split_torques(positive,negative,match_conditions):
    if not match_conditions: return None
    return Q(positive+negative,2), Q(positive-negative,2) # common, odd component

def same_window_energy(moments):
    if not moments or any(not x[5] or x[0]<=0 for x in moments):
        return None
    i=sum(dt*mi*wi for dt,mi,wi,mo,wo,ok in moments)
    o=sum(dt*mo*wo for dt,mi,wi,mo,wo,ok in moments)
    if any(mi*wi<=0 or mo*wo<0 for _,mi,wi,mo,wo,_ in moments) or not 0<=o<=i: return None
    return i,o,Q(o,i)

POWER=((1,3,4,5,2,True),(2,4,3,3,3,True))

class Test(unittest.TestCase):
    def test_bracket_is_not_a_point(self):
        self.assertEqual((first_change_band(UP,1),first_change_band(DOWN,-1)),((2,3),(2,3)))
        self.assertIsNone(first_change_band(UP[:3],1))
    def test_asynchrony_and_reversal_rejected(self):
        for seq in (UP[:-1]+(replace(UP[-1],stamp_out=2),), UP[:-1]+(replace(UP[-1],input_tick=1),)):
            with self.assertRaises(ValueError): first_change_band(seq,1)
    def test_independent_equations_for_paired_direction(self):
        common,odd=split_torques(9,5,True)
        self.assertEqual((common,odd),(Q(7),Q(2)))
        self.assertEqual((common+odd,common-odd),(9,5))
        self.assertIsNone(split_torques(9,5,False))
    def test_energy_ratio_not_arithmetic_mean(self):
        self.assertEqual(same_window_energy(POWER),(36,28,Q(7,9)))
        self.assertNotEqual(Q(7,9),(Q(5,6)+Q(3,4))/2)
    def test_not_steady_no_quotient_or_regeneration_claim(self):
        self.assertIsNone(same_window_energy((POWER[0][:-1]+(False,),)))
        self.assertIsNone(same_window_energy(((1,3,-4,5,2,True),)))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print("paper displacement brackets",first_change_band(UP,1),first_change_band(DOWN,-1))
        print("common and direction-odd paper torque",split_torques(9,5,True))
        print("synthetic energy totals and ratio",same_window_energy(POWER))
        print("Fictional samples only, no real performance, test or qualification.")
    else: sys.exit("use --test or no argument")
