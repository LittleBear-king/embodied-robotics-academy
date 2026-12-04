import unittest
from audit import audit, fixture
class Test(unittest.TestCase):
    def test_baseline(self):
        r=audit(fixture())
        self.assertFalse(r['pass'])
        self.assertEqual([r['layers'][k]['joint'] for k in ('lower','middle','upper')],[2,1,1])
        self.assertEqual(r['reasons'],dict(missing_record=1,missing_pair=1,out_of_band=1,settling=1,unknown=1))
    def test_duplicate(self):
        with self.assertRaises(ValueError): audit(fixture()+fixture()[:1])
    def test_order(self):
        self.assertEqual(audit(fixture()),audit(list(reversed(fixture()))))
    def test_empty(self):
        self.assertEqual(audit([])['reasons'],{'missing_record':9})
    def test_infinite_and_bool(self):
        r=audit([('upper',0,float('inf'),22.,'ready'),('upper',1,True,1,'ready')])
        self.assertEqual(r['layers']['upper']['paired'],0)
    def test_recovery(self):
        rows=fixture()
        rows[4]=('middle',1,21.,21.,'ready')
        rows.append(('upper',1,23.,23.,'ready'))
        self.assertTrue(audit(rows)['pass'])
    def test_unknown_slot(self):
        with self.assertRaises(ValueError): audit([('upper',True,21,21,'ready')])
    def test_unknown_state(self):
        with self.assertRaises(ValueError): audit([('upper',0,21,21,'stable')])
if __name__=='__main__': unittest.main()
