import unittest
from lease import Registry,State
class Tests(unittest.TestCase):
    def setUp(self):
        self.r=Registry()
        self.r.open('pose','zero-v1')
    def test_drain_preserves_read(self):
        ref=self.r.borrow('pose')
        self.r.drain('pose')
        self.assertEqual(self.r.read(ref),'zero-v1')
        with self.assertRaises(RuntimeError):self.r.borrow('pose')
    def test_last_release(self):
        a,b=self.r.borrow('pose'),self.r.borrow('pose')
        self.r.drain('pose')
        self.r.release(a)
        self.assertEqual(self.r.observe('pose'),(1,State.DRAINING,1))
        self.r.release(b)
        self.assertEqual(self.r.observe('pose'),(1,State.RETIRED,0))
    def test_immediate_retire(self):
        self.r.drain('pose')
        self.assertEqual(self.r.observe('pose'),(1,State.RETIRED,0))
    def test_no_replace_until_retired(self):
        ref=self.r.borrow('pose')
        self.r.drain('pose')
        with self.assertRaises(RuntimeError):self.r.open('pose','v2')
        self.assertEqual(self.r.read(ref),'zero-v1')
    def test_generational_identity(self):
        old=self.r.borrow('pose')
        self.r.release(old)
        self.r.drain('pose')
        self.r.open('pose','zero-v2')
        new=self.r.borrow('pose')
        with self.assertRaises(RuntimeError):self.r.read(old)
        self.assertEqual((new.generation,self.r.read(new)),(2,'zero-v2'))
    def test_release_once(self):
        ref=self.r.borrow('pose')
        self.r.release(ref)
        with self.assertRaises(RuntimeError):self.r.release(ref)
        self.assertEqual(self.r.observe('pose'),(1,State.ACTIVE,0))
if __name__=='__main__':unittest.main()
