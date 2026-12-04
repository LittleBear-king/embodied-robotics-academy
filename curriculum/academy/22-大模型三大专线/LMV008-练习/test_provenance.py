from unittest import TestCase,main
from provenance import *
class T(TestCase):
    def test_base(self):
        r=audit(load(),"evaluate")
        self.assertEqual([k for k in r if r[k]["eligible"]],["clip-c","raw-c"])
        self.assertEqual([k for k in r if r[k]["affected_by_withdrawal"]],["clip-a","features-a","mix-ac","raw-a"])
    def test_both_sources(self):
        r=audit(load(),"evaluate")
        self.assertEqual(r["mix-bc"]["sources"],["paper-b","paper-c"])
        self.assertEqual(r["mix-bc"]["missing_scope"],["paper-b"])
        self.assertEqual(audit(load(),"study")["mix-bc"]["missing_scope"],["paper-c"])
    def test_no_override(self):
        r=audit(load(),"evaluate")
        self.assertFalse(r["mix-ac"]["eligible"])
        self.assertEqual(r["mix-ac"]["missing_scope"],[])
    def test_cycle(self):
        d=load(); d["objects"]["clip-a"]["parents"]=["features-a"]
        with self.assertRaisesRegex(ValueError,"cycle"): audit(d,"study")
    def test_dangling(self):
        d=load();d["objects"]["clip-a"]["parents"]=["missing"]
        with self.assertRaisesRegex(ValueError,"missing parent"): audit(d,"study")
    def test_unset(self):
        d=load();del d["permissions"]["paper-b"]
        with self.assertRaisesRegex(ValueError,"missing permission"): audit(d,"study")
    def test_unknown_scope(self):
        with self.assertRaisesRegex(ValueError,"unknown use"): audit(load(),"publish")
    def test_unknown_withdraw(self):
        d=load();d["withdrawn"]=["not-known"]
        with self.assertRaisesRegex(ValueError,"unknown withdrawal"): audit(d,"evaluate")
if __name__=="__main__": main()
