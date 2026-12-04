import unittest
from view import View
class Tests(unittest.TestCase):
    def setUp(self):
        self.image={'/cfg/id':'lab','/data/a':'old','/opt/name':'robot'}
        self.a=View(self.image,{'/data':{'a':'trial'},'/data/run':{'a':'fresh'}})
        self.b=View(self.image)
    def test_same_spelling(self):
        self.assertEqual(self.a.resolve('/data/a'),('mount:/data','trial'))
        self.assertEqual(self.b.resolve('/data/a'),('image','old'))
    def test_mount_masks_subtree_not_fallback(self):
        self.a.mounts[next(iter(self.a.mounts))].clear()
        with self.assertRaises(KeyError): self.a.resolve('/data/a')
    def test_longest_component_prefix(self):
        self.assertEqual(self.a.resolve('/data/run/a')[1],'fresh')
        with self.assertRaises(KeyError): self.a.resolve('/database/a')
    def test_upper_is_independent(self):
        self.a.put('/cfg/id','bench')
        self.assertEqual(self.a.resolve('/cfg/id'),('upper','bench'))
        self.assertEqual(self.b.resolve('/cfg/id')[1],'lab')
    def test_deletion_and_recreation(self):
        self.a.remove('/opt/name')
        with self.assertRaises(KeyError): self.a.resolve('/opt/name')
        self.assertEqual(self.b.resolve('/opt/name')[1],'robot')
        self.a.put('/opt/name','duck')
        self.assertEqual(self.a.resolve('/opt/name')[1],'duck')
    def test_readonly(self):
        with self.assertRaises(PermissionError): self.a.put('/data/a','!')
    def test_recreate(self):
        self.a.put('/cfg/id','local')
        self.assertEqual(View(self.image).resolve('/cfg/id')[1],'lab')
    def test_input_limits(self):
        for bad in ('cfg/id','/cfg/../data/a','//data/a'):
            with self.assertRaises(ValueError): self.a.resolve(bad)
if __name__=='__main__': unittest.main(verbosity=2)
