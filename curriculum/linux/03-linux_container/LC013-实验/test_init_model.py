import unittest
from init_model import Scope
class Tests(unittest.TestCase):
    def setUp(self):
        self.s=Scope()
        self.s.spawn('parent')
        self.s.spawn('child','parent')
    def test_orphan_still_running(self):
        self.s.finish('parent','done')
        self.assertEqual((self.s.workers['child'].parent,self.s.workers['child'].state),('init','running'))
    def test_reap_requires_event(self):
        with self.assertRaises(ValueError):self.s.reap('parent','child')
    def test_reap_requires_owner(self):
        self.s.finish('child','error')
        with self.assertRaises(ValueError):self.s.reap('init','child')
        self.assertEqual(self.s.reap('parent','child'),'error')
    def test_pending_adopted_too(self):
        self.s.finish('child','error')
        self.s.finish('parent','done')
        self.assertEqual(self.s.reap('init','child'),'error')
    def test_once(self):
        self.s.finish('parent','done')
        self.assertEqual(self.s.reap('init','parent'),'done')
        with self.assertRaises(ValueError):self.s.reap('init','parent')
    def test_namespace_lifetime(self):
        self.s.finish('child','done')
        self.s.init_lost()
        self.assertEqual(self.s.workers['parent'].state,'scope-stopped')
        self.assertEqual(self.s.workers['child'].state,'pending')
        with self.assertRaises(ValueError):self.s.spawn('replacement')
if __name__=='__main__':unittest.main()
