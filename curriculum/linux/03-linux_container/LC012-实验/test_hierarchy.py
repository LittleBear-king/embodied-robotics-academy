import unittest
from hierarchy import Diagram
class Tests(unittest.TestCase):
    def setUp(self):
        d=self.d=Diagram()
        d.add_scope('left','root')
        d.add_scope('right','root')
        d.add_scope('deep','left')
        d.add('outside','root',{'root':80})
        d.add('left-init','left',{'root':100,'left':1})
        d.add('right-init','right',{'root':101,'right':1})
        d.add('left-worker','left',{'root':102,'left':7})
        d.add('right-worker','right',{'root':103,'right':7})
        d.add('deep-worker','deep',{'root':110,'left':14,'deep':3})
    def test_three_visible_ids(self):
        self.assertEqual([self.d.pid(s,'deep-worker') for s in ('root','left','deep')],[110,14,3])
    def test_sibling_same_number(self):
        self.assertEqual((self.d.lookup('left',7),self.d.lookup('right',7)),('left-worker','right-worker'))
    def test_child_does_not_see_parent_or_sibling(self):
        for task in ('outside','right-worker','left-worker'):
            self.assertIsNone(self.d.pid('deep',task))
    def test_listing_mount_controls_names(self):
        self.assertEqual(set(self.d.listing('left')),{1,7,14})
        self.assertEqual(set(self.d.listing('deep')),{3})
    def test_vector_is_mount_relative(self):
        self.assertEqual(self.d.vector('root','deep-worker','deep'),(110,14,3))
        self.assertEqual(self.d.vector('left','deep-worker','deep'),(14,3))
        with self.assertRaises(ValueError): self.d.vector('right','deep-worker','deep')
    def test_invalid_map(self):
        with self.assertRaises(ValueError): self.d.add('bad','deep',{'root':111,'deep':4})
        with self.assertRaises(ValueError): self.d.add('collision','left',{'root':112,'left':7})
if __name__=='__main__':unittest.main()
