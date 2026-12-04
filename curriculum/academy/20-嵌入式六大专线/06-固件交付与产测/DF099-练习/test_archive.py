from dataclasses import replace
from itertools import permutations,product
import unittest
from archive import Row, pack, reopen

def sample():
    return (Row("01","ok"),Row("02","bad"),Row("03","unknown"))

class Archive(unittest.TestCase):
    def test_report_and_frozen_inputs(self):
        source=list(sample())
        seal=pack(source)
        source[0]=Row("01","bad")
        self.assertEqual(reopen(seal),(1,1,1,3))
        with self.assertRaises(ValueError):
            reopen(replace(seal,rows=tuple(source)))

    def test_grid(self):
        values=("ok","bad","unknown")
        for states in product(values,repeat=3):
            cards=tuple(Row(f"0{i}",v) for i,v in enumerate(states,1))
            self.assertEqual(reopen(pack(cards)),tuple(states.count(s) for s in values)+(3,))

    def test_order_and_equal_report(self):
        first=pack(sample())
        for rows in permutations(sample()):
            self.assertEqual(pack(rows),first)
        changed=pack([Row("01","bad"),Row("02","ok"),Row("03","unknown")])
        self.assertNotEqual(first.fingerprint,changed.fingerprint)
        self.assertEqual(reopen(first),reopen(changed))

    def test_complete_and_version(self):
        for rows in (sample()[:-1],sample()+sample()[:1],
                     sample()[:2]+(Row("99","unknown"),),
                     sample()[:2]+(Row("03","maybe"),)):
            with self.assertRaises(ValueError):
                pack(rows)
        original=pack(sample())
        for changed in (replace(original,rule="count-v2"),replace(original,reported=(3,0,0,3))):
            with self.assertRaises(ValueError):
                reopen(changed)
