import itertools
import unittest
from dataclasses import replace
from card import Card, assess

class TestCard(unittest.TestCase):
    def test_gate_grid(self):
        n=0
        for same, valid, frame, image in itertools.product((None,False,True),repeat=4):
            for kind in ("precise-data","imprecise-data","entry","exit","fetch","mixed",None):
                c=Card(same,kind,valid,'地点甲',frame,image,'指令乙')
                addr,pc=assess(c)
                expected_addresses={'precise-data'} if same and valid else set()
                expected_pcs={'precise-data','fetch'} if same and frame and image else set()
                self.assertEqual(addr,'地点甲' if kind in expected_addresses else None)
                self.assertEqual(pc,'指令乙' if kind in expected_pcs else None)
                n+=1
        self.assertEqual(n,567)

    def test_raw_is_not_public(self):
        evidence=Card(True,'imprecise-data',True,'旧地点',True,True,'当前指令')
        self.assertEqual(assess(evidence),(None,None))
        self.assertEqual(assess(replace(evidence,location='新地点',instruction='另一指令')),(None,None))

    def test_independent_semantics(self):
        evidence=Card(True,'precise-data',True,'地点甲',True,True,'指令乙')
        self.assertEqual(assess(evidence),('地点甲','指令乙'))
        self.assertEqual(assess(replace(evidence,valid_location=False)),(None,'指令乙'))
        self.assertEqual(assess(replace(evidence,frame=False)),('地点甲',None))
        self.assertEqual(assess(replace(evidence,location=None)),(None,'指令乙'))
        self.assertEqual(assess(replace(evidence,kind='fetch')),(None,'指令乙'))

    def test_malformed(self):
        with self.assertRaises(ValueError):
            assess(Card(1,'precise-data',True,'地点甲',True,True,'指令乙'))
        with self.assertRaises(ValueError):
            assess(Card(True,'other',True,'地点甲',True,True,'指令乙'))
