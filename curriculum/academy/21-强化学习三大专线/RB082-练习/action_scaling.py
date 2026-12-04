"""Offline paper map with rational arithmetic; no simulator, robot, or input files."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


@dataclass(frozen=True)
class Axis:
    key:str
    center:int
    slope:int
    lower:int
    upper:int


AXES=(Axis("A",30,20,15,42),Axis("B",-10,-40,-18,8))


def clamp(x,l,h):
    return min(h,max(l,x))


def preimage(a):
    if a.slope==0 or a.lower>a.upper or not a.key:
        raise ValueError("invalid paper axis")
    lo,hi=sorted((F(a.lower-a.center,a.slope),F(a.upper-a.center,a.slope)))
    return lo,hi


def scalar(a,u,route="target"):
    lo,hi=preimage(a)
    z=F(u)
    if route=="target":
        requested=a.center+a.slope*z
        return clamp(requested,a.lower,a.upper)
    if route=="raw-equiv":
        return a.center+a.slope*clamp(z,lo,hi)
    raise ValueError("unknown clamping context")


def vector(axes,actions,route="target"):
    keys=[c.key for c in axes]
    inputs=[k for k,_ in actions]
    if not keys or len(set(keys))!=len(keys) or len(set(inputs))!=len(inputs) or set(inputs)!=set(keys):
        raise ValueError("wrong action identities")
    values=dict(actions)
    return {a.key:scalar(a,values[a.key],route) for a in axes}


class Tests(unittest.TestCase):
    def test_map(self):
        self.assertEqual(vector(AXES,(("A",F(1,2)),("B",F(-1,2)))),{"A":40,"B":8})
        self.assertEqual(vector(AXES,(("A",F(-1,2)),("B",F(1,2)))),{"A":20,"B":-18})
        self.assertEqual(vector(AXES,(("A",0),("B",0))),{"A":30,"B":-10})

    def test_preimage(self):
        self.assertEqual(preimage(AXES[0]),(F(-3,4),F(3,5)))
        self.assertEqual(preimage(AXES[1]),(F(-9,20),F(1,5)))
        self.assertEqual(scalar(AXES[1],F(-9,20)),8)
        self.assertEqual(scalar(AXES[1],F(1,5)),-18)

    def test_identity(self):
        a=(("A",F(1,2)),("B",F(-1,2)))
        self.assertEqual(vector(AXES,a[::-1]),vector(AXES,a))
        for xs in (a[:1],a+(("A",0),),a[:1]+(("C",0),)):
            with self.assertRaises(ValueError):
                vector(AXES,xs)

    def test_invalid(self):
        for a in (replace(AXES[0],slope=0),replace(AXES[0],lower=50),replace(AXES[0],key="")):
            with self.assertRaises(ValueError):
                preimage(a)
        with self.assertRaises(ValueError):
            scalar(AXES[0],0,"untagged")

    def test_raw_box_is_not_target_box(self):
        a=AXES[0]
        paper_input=F(4,5)
        self.assertEqual(clamp(paper_input,-1,1),paper_input)
        self.assertEqual(a.center+a.slope*paper_input,46)
        self.assertEqual(scalar(a,paper_input),42)

    def test_exact_equivalence(self):
        for center,slope,bounds,u in product((-10,0,3),(-5,-2,2,5),
                                             ((-8,9),(-1,1),(0,0)),
                                             (F(n,5) for n in range(-20,21))):
            a=Axis("X",center,slope,*bounds)
            self.assertEqual(scalar(a,u),scalar(a,u,"raw-equiv"))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        u=(("A",F(1,2)),("B",F(-1,2)))
        print(json.dumps({"contract":"paper-action-scale-v1","unit":"paper degree",
            "affine":[a.center+a.slope*x for a,(_,x) in zip(AXES,u)],
            "bounded":vector(AXES,u),"preimage":[preimage(a) for a in AXES],
            "hardware_run":False},default=str,sort_keys=True))
    else:
        unittest.main()
