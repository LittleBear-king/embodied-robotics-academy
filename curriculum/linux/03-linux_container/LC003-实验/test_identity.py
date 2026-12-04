import unittest
from identity import Subject,Node,translate,decide,check_path
class Tests(unittest.TestCase):
    def setUp(self):
        self.s=Subject(210,25,frozenset({40}))
    def test_no_fallback(self):
        self.assertEqual(decide(self.s,Node(210,40,0o047),4),('owner',0,False))
    def test_supplementary(self):
        self.assertEqual(decide(self.s,Node(108,40,0o640),4),('group',4,True))
    def test_primary(self):
        self.assertEqual(decide(self.s,Node(108,25,0o640),2),('group',4,False))
    def test_require_all(self):
        self.assertFalse(decide(self.s,Node(108,25,0o640),6)[2])
    def test_other(self):
        self.assertEqual(decide(self.s,Node(108,41,0o644),4),('other',4,True))
    def test_dir_search(self):
        self.assertEqual(check_path(self.s,[Node(108,40,0o740)],Node(108,41,0o644),4),
                         ('directory:0','group',False))
    def test_known_file_without_listing(self):
        self.assertEqual(check_path(self.s,[Node(108,40,0o710)],Node(108,41,0o644),4),
                         ('leaf','other',True))
    def test_mapping_edges(self):
        spans=[(0,100000,32),(64,200000,16)]
        self.assertEqual([translate(i,spans) for i in [0,31,32,64,79,80]],
                         [100000,100031,None,200000,200015,None])
    def test_bad_maps(self):
        for spans in [[(0,100,4),(3,205,4)],[(0,100,4),(8,102,4)],[(0,10,0)]]:
            with self.assertRaises(ValueError): translate(1,spans)
    def test_refuse_privilege(self):
        with self.assertRaises(ValueError): decide(Subject(0,0),Node(108,41,0),4)
if __name__=='__main__': unittest.main(verbosity=2)
