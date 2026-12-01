"""Exact rational translation-only ICP, matched targets shared per step."""
import sys
import unittest
from dataclasses import dataclass
from fractions import Fraction as F

WALL_SCAN=((-2,0),(-1,0),(0,0),(1,0),(2,0))
WALL=tuple((x,0,1) for x in range(-6,7))  # normal coordinate axis y
CORNER_SCAN=((0,0),(2,0),(4,0),(0,2),(0,4))
CORNER=((0,0,1),(2,0,1),(4,0,1),(0,2,0),(0,4,0))


@dataclass(frozen=True)
class Outcome:
    shift: tuple
    scores: tuple
    rank: int
    mode: str
    reason: str


def match(src, dst, t):
    return tuple(min(dst, key=lambda q: ((p[0]+t[0]-q[0])**2
                                        +(p[1]+t[1]-q[1])**2))
                 for p in src)


def residual(src, pairs, t, mode):
    s=0
    for p,q in zip(src,pairs,strict=True):
        axes=(0,1) if mode=="point" else (q[2],)
        s+=sum((p[k]+t[k]-q[k])**2 for k in axes)
    return F(s,len(src))


def solve(src,dst,start,mode,budget=16):
    if mode not in ("point","normal") or not src or not dst or budget<1:
        raise ValueError("invalid synthetic input")
    t=tuple(map(F,start))
    trace=[]
    for _ in range(budget):
        pairs=match(src,dst,t)
        offsets=[[],[]]
        for p,q in zip(src,pairs,strict=True):
            for k in ((0,1) if mode=="point" else (q[2],)):
                offsets[k].append(q[k]-p[k])
        rank=sum(bool(vals) for vals in offsets)
        nxt=tuple(F(sum(vals),len(vals)) if vals else t[k]
                  for k,vals in enumerate(offsets))
        trace.append((residual(src,pairs,t,mode),residual(src,pairs,nxt,mode)))
        if nxt==t:
            return Outcome(nxt,tuple(trace),rank,mode,"stationary")
        t=nxt
    return Outcome(t,tuple(trace),rank,mode,"budget")


class Tests(unittest.TestCase):
    def test_wall_projection_null_and_retains_prior(self):
        result=solve(WALL_SCAN,WALL,(F(1,4),2),"normal")
        self.assertEqual((result.shift,result.rank,result.reason),((F(1,4),0),1,"stationary"))
        pairs=match(WALL_SCAN,WALL,(0,0))
        self.assertEqual(residual(WALL_SCAN,pairs,(100,0),"normal"),0)

    def test_same_input_discrete_point_alias(self):
        for mode,rank in (("point",2),("normal",1)):
            result=solve(WALL_SCAN,WALL,(1,2),mode)
            self.assertEqual((result.shift,result.rank,result.scores[-1][-1]),((1,0),rank,0))
        self.assertEqual(solve(WALL_SCAN,WALL,(F(1,4),2),"point").shift,(0,0))

    def test_two_normals(self):
        for mode in ("point","normal"):
            result=solve(CORNER_SCAN,CORNER,(F(1,4),F(1,4)),mode)
            self.assertEqual((result.shift,result.rank,result.scores[-1][-1]),((0,0),2,0))

    def test_frozen_target_descent(self):
        for src,dst in ((WALL_SCAN,WALL),(CORNER_SCAN,CORNER)):
            for mode in ("point","normal"):
                result=solve(src,dst,(1,2),mode)
                self.assertTrue(all(post<=pre for pre,post in result.scores))

    def test_same_counts(self):
        self.assertEqual(len(WALL_SCAN),len(CORNER_SCAN))
        self.assertEqual(len(match(CORNER_SCAN,CORNER,(0,0))),5)


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name,src,dst in (("wall",WALL_SCAN,WALL),("corner",CORNER_SCAN,CORNER)):
            for initial in ((F(1,4),F(1,4)),(1,2)):
                for mode in ("point","normal"):
                    print(name,initial,solve(src,dst,initial,mode))
    else:
        raise SystemExit("usage: normal_align.py [--test]")
