from fractions import Fraction as F
from itertools import product
from pathlib import Path
import unittest
import json

from model import bound,interval,report

CARDS=json.loads(Path(__file__).with_name("cases.json").read_text())


def direct(h,k,v,box,yaw=None,linear=None):
    # Calculate signed linear speeds separately from rotation contribution.
    rotation=v*k
    left=v-h*rotation
    right=v+h*rotation
    a,b,c,d=box
    return (-a<=left<=b and -c<=right<=d and
            (yaw is None or abs(rotation)<=yaw) and (linear is None or v<=linear))


class Synthetic(unittest.TestCase):
    def test_paper(self):
        reports=[report(c) for c in CARDS]
        self.assertEqual([r["cap"] for r in reports],["8/3","1","0","2","8/3","1"])
        self.assertEqual(reports[4]["active"],("linear","right forward","yaw"))
        self.assertIsNone(reports[2]["curve"])
        x,y=F(3,2),F(4)
        self.assertEqual((y-x)/(y+x),F(5,11))
        with self.assertRaises(ValueError):
            interval(1,0,(1,1,1,1))

    def test_grid_inverse(self):
        n=0
        for h,k,box in product((F(1,2),F(1),F(2)),
                               (F(i,2) for i in range(-6,7)),product(range(3),repeat=4)):
            cap,_=bound(h,k,box)
            self.assertTrue(direct(h,k,cap,box))
            self.assertFalse(direct(h,k,cap+F(1,30),box))
            for i in range(1,9):
                v=F(i,4)
                legal=direct(h,k,v,box)
                limits=interval(h,v,box)
                self.assertEqual(legal,cap>=v)
                self.assertEqual(legal,limits is not None and limits[0]<=k<=limits[1])
                n+=1
        self.assertEqual(n,25272)

    def test_joint_and_mirror(self):
        for h,k,w,v in product((F(1),F(2)),range(-3,4),range(4),range(4)):
            box=(1,4,2,5)
            right=box[2:]+box[:2]
            cap,a=bound(h,k,box,w,v)
            other,b=bound(h,-k,right,w,v)
            self.assertEqual(cap,other)
            translate=lambda q:q.replace("left","tmp").replace("right","left").replace("tmp","right")
            self.assertEqual(set(map(translate,a)),set(b))
            self.assertTrue(direct(h,k,cap,box,w,v))
            self.assertFalse(direct(h,k,cap+F(1,30),box,w,v))
