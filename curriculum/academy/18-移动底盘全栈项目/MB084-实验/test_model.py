from itertools import combinations,product
from pathlib import Path
import json
import unittest

from model import evaluate

CASES=json.loads(Path(__file__).with_name("cases.json").read_text())


def oracle(rows,manual):
    marked={k for _,a,b in manual for k in range(a,b)}
    spans={"pause":set(),"net advance":set(),"unknown":set()}
    for left,right in zip(rows,rows[1:]):
        cls=("unknown" if left[3]!=right[3] else
             "pause" if left[4]==right[4] else "net advance")
        spans[cls].update(range(left[6],right[6]))
    return ({mode:dict(manual=len(points&marked),unmarked=len(points-marked))
             for mode,points in spans.items()},len(marked))


class Paper(unittest.TestCase):
    def test_example(self):
        r,s=map(evaluate,CASES)
        self.assertEqual(r["manual_total"],3)
        self.assertEqual(r["buckets"]["pause"],dict(manual=2,unmarked=1))
        self.assertEqual(r["buckets"]["net advance"],dict(manual=1,unmarked=3))
        self.assertEqual(s["buckets"]["unknown"],dict(manual=2,unmarked=1))
        self.assertEqual(s["segments"][0]["observe_delta"],0)
        self.assertIsNone(s["segments"][1]["source_delta"])
        self.assertEqual(s["segments"][1]["sim_delta"],1)

    def test_exhaustive_cells(self):
        spans=list(combinations(range(5),2))
        n=0
        for split,kind,mark1,mark2 in product(range(5),product(range(3),repeat=2),spans,spans):
            def next_mark(e,x,choice):
                if choice==0:
                    return e,x
                if choice==1:
                    return e,x+1
                return e+1,0
            e1,x1=next_mark(0,0,kind[0])
            e2,x2=next_mark(e1,x1,kind[1])
            rows=[("a","R",0,0,0,"W",0),("b","R",1,e1,x1,"W",split),
                  ("c","R",2,e2,x2,"W",4)]
            manual=[("W",*mark1),("W",*mark2)]
            r=evaluate(dict(rows=rows,manual=manual))
            self.assertEqual((r["buckets"],r["manual_total"]),oracle(rows,manual))
            self.assertEqual(sum(sum(v.values()) for v in r["buckets"].values()),4)
            n+=1
        self.assertEqual(n,4500)

    def test_shift_and_reject(self):
        src=CASES[1]
        changed=dict(rows=[row[:-1]+[row[-1]+20] for row in src["rows"]],
                     manual=[[e,a+20,b+20] for e,a,b in src["manual"]])
        self.assertEqual(evaluate(src),evaluate(changed))
        with self.assertRaises(ValueError):
            evaluate(dict(src,manual=[("W",1,20)]))
        with self.assertRaises(ValueError):
            evaluate(dict(src,manual=[("other",1,2)]))
