from dataclasses import replace
from itertools import permutations,product
import unittest
from handoff import Event, audit

def rows():
    return (Event("cold-paper","rom","offered","r1",1),
            Event("cold-paper","loader","entered","r1",2),
            Event("cold-paper","loader","offered","a1",3),
            Event("cold-paper","app","entered","a1",4))

class Handoff(unittest.TestCase):
    def test_complete_subsets(self):
        for flags in product((False,True),repeat=4):
            out = audit(row for row,flag in zip(rows(),flags) if flag)
            r,l,p,a = flags
            self.assertEqual(out, (r,l,p,a,r and l,p and a))

    def test_reordered(self):
        for sample in permutations(rows()):
            self.assertEqual(audit((*sample,*sample)),(True,)*6)

    def test_wrong_target_and_same_tick(self):
        r,l,p,a=rows()
        self.assertEqual(audit((r,replace(l,target="other"),p,a)),
                         (True,True,True,True,False,True))
        self.assertEqual(audit((r,l,p,replace(a,tick=3))),
                         (True,True,True,True,True,False))
        self.assertEqual(audit((replace(r,target="other"),l,p,a)),
                         (True,True,True,True,False,True))
        self.assertEqual(audit((r,replace(l,run="old"),p,a)),
                         (True,False,True,True,False,True))

    def test_contract_conflicts(self):
        r,l,p,a=rows()
        for bad in (replace(r,tick=True),replace(r,stage="app"),
                    replace(r,target="")):
            with self.assertRaises(ValueError):
                audit((bad,))
        with self.assertRaises(ValueError):
            audit((*rows(),replace(l,tick=10)))
