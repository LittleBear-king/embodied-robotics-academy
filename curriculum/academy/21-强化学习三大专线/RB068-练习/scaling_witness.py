"""Synthetic scalar recurrence, exact fractions, no external inputs."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def trajectory(p, commands, forces, start=0, step=F(1,2)):
    m,g,c=p
    if m<=0 or g<=0 or c<0 or step<=0 or len(commands)!=len(forces):
        raise ValueError("invalid paper contract")
    v=F(start)
    result=[v]
    for u,f in zip(commands,forces):
        v+=step*(g*u-c*v+f)/m
        result.append(v)
    return tuple(result)


def identify(pairs):
    """Coefficient rank for velocity-difference rows g/m, c/m, 1/m."""
    rows=[[F(u),F(-v),F(f)] for u,v,f in pairs]
    rank=0
    for j in range(3):
        hit=next((i for i in range(rank,len(rows)) if rows[i][j]),None)
        if hit is None:
            continue
        rows[rank],rows[hit]=rows[hit],rows[rank]
        pivot=rows[rank][j]
        rows[rank]=[x/pivot for x in rows[rank]]
        for i in range(rank+1,len(rows)):
            factor=rows[i][j]
            rows[i]=[a-factor*b for a,b in zip(rows[i],rows[rank])]
        rank+=1
    return rank


A=(2,4,2)
B=(4,8,4)
U=(1,1,0,0,0)
BASE=(0,0,0,0,0)
FORK=(0,0,0,0,2)


class Tests(unittest.TestCase):
    def test_trace(self):
        want=tuple(map(F,(0,1,F(3,2),F(3,4),F(3,8),F(3,16))))
        self.assertEqual(trajectory(A,U,BASE),want)
        self.assertEqual(trajectory(B,U,BASE),want)

    def test_independent_witness(self):
        x,y=trajectory(A,U,FORK),trajectory(B,U,FORK)
        self.assertEqual(x[:-1],y[:-1])
        self.assertEqual((x[-1],y[-1],x[-1]-y[-1]),(F(11,16),F(7,16),F(1,4)))

    def test_rank(self):
        x=trajectory(A,U,FORK)
        self.assertEqual(identify(zip(U,x,BASE)),2)
        self.assertEqual(identify(zip(U,x,FORK)),3)
        self.assertEqual(identify(((1,2,0),)*9),1)
        self.assertEqual(identify(((1,0,2),(1,1,2),(0,3,0))),2)

    def test_invalid(self):
        for p,u,f in (((0,4,2),U,BASE),((2,-4,2),U,BASE),
                      ((2,4,-2),U,BASE),(A,U,BASE[:-1])):
            with self.assertRaises(ValueError):
                trajectory(p,u,f)

    def test_closed_form_oracle(self):
        for u in product((-1,0,1),repeat=4):
            for start,k in product((-1,0,1),range(1,5)):
                expected=tuple(F(start,2**i)+sum(F(q,2**(i-j-1))
                                   for j,q in enumerate(u[:i])) for i in range(5))
                self.assertEqual(trajectory(tuple(k*x for x in A),u,(0,)*4,start),expected)

    def test_response_difference(self):
        for u in product((0,1),repeat=4):
            for f in product((-1,0,1),repeat=4):
                a,b=trajectory(A,u,f),trajectory(B,u,f)
                expected=tuple(sum((F(q,8*2**(i-j-1)) for j,q in enumerate(f[:i])),
                                   F(0)) for i in range(5))
                self.assertEqual(tuple(x-y for x,y in zip(a,b)),expected)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        x=trajectory(A,U,FORK)
        print(json.dumps({"contract":"paper-scaling-v1", "units":["kg","N/command","N*s/m"],
          "baseline":list(map(str,trajectory(A,U,BASE))),
          "fork":[str(x[-1]),str(trajectory(B,U,FORK)[-1])],
          "rank":[identify(zip(U,x,BASE)),identify(zip(U,x,FORK))]},sort_keys=True))
    else:
        unittest.main()
