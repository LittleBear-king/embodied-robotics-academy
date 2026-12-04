from domain import Sample, classify
import unittest

def S(t, mv=1800, **kw):
    return Sample(t, kw.get('enable',True), mv, kw.get('u',10),
                  kw.get('reset',True),kw.get('peer',True))
def reasons(series, **kw):
    return [s for t,s in classify(series,**kw)]

class Domain(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(reasons([S(i) for i in range(4)]), ['settling']*3+['eligible'])
    def test_gap(self):
        self.assertEqual(reasons([S(i) for i in [0,1,2,4,5,6,7]]), ['settling']*6+['eligible'])
    def test_thresholds(self):
        self.assertEqual(reasons([S(0,1705),S(1,1689),S(2,1710),S(3,1890),S(4,1891)],dwell=0),
                         ['uncertain','outside','eligible','eligible','uncertain'])
    def test_missing_disable_and_restart(self):
        self.assertEqual(reasons([S(0),S(1),S(2,None),S(3),S(4,enable=False),S(5),S(6),S(7),S(8)]),
                         ['settling','settling','unobserved','settling','disabled','settling','settling','settling','eligible'])
    def test_gates(self):
        self.assertEqual(reasons([S(0,reset=False),S(1,peer=False),S(2)],dwell=0),
                         ['reset','peer','eligible'])
    def test_bad(self):
        for seq in [[S(0),S(0)],[S(3),S(2)],[S(1,u=-1)]]:
            with self.subTest(seq=seq), self.assertRaises(ValueError):
                reasons(seq)
if __name__ == "__main__":
    unittest.main()
