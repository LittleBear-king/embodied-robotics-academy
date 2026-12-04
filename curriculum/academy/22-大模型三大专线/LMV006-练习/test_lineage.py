from unittest import TestCase,main
from lineage import *
class T(TestCase):
    def edit(self,mod,**changes):
        q=load();q[0]['modalities'][mod].update(changes);return q
    def test_base(self):
        r=audit(load())
        self.assertEqual([x['vision_pose_ready'] for x in r['events']],[True,False,False])
        self.assertEqual([x['values']['audio'] for x in r['events']],[None,0,None])
        self.assertEqual(r['counts']['audio'],{'observed':1,'missing':1,'not_applicable':1})
    def test_false_zero(self):
        with self.assertRaises(ValueError): audit(self.edit('audio',value=0))
    def test_missing_key(self):
        r=load();del r[0]['modalities']['audio']
        with self.assertRaises(ValueError):audit(r)
    def test_no_source(self):
        with self.assertRaises(ValueError):audit(self.edit('vision',source=None))
    def test_bool(self):
        with self.assertRaises(ValueError):audit(self.edit('vision',value=False))
    def test_no_reason(self):
        with self.assertRaises(ValueError):audit(self.edit('audio',reason=None))
    def test_fake_source(self):
        with self.assertRaises(ValueError):audit(self.edit('audio',source='ghost'))
    def test_duplicate(self):
        r=load()
        with self.assertRaises(ValueError):audit(r+r[:1])
if __name__=="__main__":main()
