import itertools
import unittest
from model import PaperMount, report

class TestRegistration(unittest.TestCase):
    def test_examples(self):
        x=report()
        self.assertFalse(x["type_only"]["state"]["mounts"])
        self.assertEqual(x["type_only"]["returns"][1],{"rejected":"begin"})
        self.assertEqual(x["prepared_only"]["state"]["contexts"]["c"]["volume"],1)
        self.assertFalse(x["prepared_only"]["state"]["mounts"])
        self.assertEqual(x["publication"]["state"]["mounts"],[["N0","logs",1,1]])
        self.assertEqual(x["distinct_views"]["state"]["mounts"],[["N0","logs",1,1],["N1","logs",1,2]])
        self.assertEqual(x["bad_source"]["returns"][3],{"rejected":"source rejected"})
        self.assertFalse(x["bad_source"]["state"]["types"])
        self.assertEqual(x["occupied"]["returns"][8],{"rejected":"occupied synthetic slot"})
        self.assertEqual(x["occupied"]["state"]["mounts"],[["N0","logs",1,2]])
        self.assertEqual(x["reuse_name"]["returns"][5],{"rejected":"synthetic live holder"})
        self.assertEqual(x["reuse_name"]["returns"][8],{"ok":2})

    def test_all_guard_permutations(self):
        for seq in itertools.permutations(("begin","set_mode","prepare","attach")):
            x=PaperMount()
            x.step("register","t")
            commands={"begin":("c","t"),"set_mode":("c","ro"),"prepare":("c",True),"attach":("c","N0","x")}
            first_error=False
            for step in seq:
                before=x.state()
                try:
                    x.step(step,*commands[step])
                except ValueError:
                    first_error=True
                    self.assertEqual(x.state(),before)
            correct=seq==("begin","set_mode","prepare","attach")
            self.assertEqual(bool(x.mounts),correct)
            self.assertEqual(not first_error,correct)

    def test_namespace_matrix(self):
        n=0
        for first,second,slot_a,slot_b,mode in itertools.product(("N0","N1"),("N0","N1"),
                                                               ("a","b"),("a","b"),("ro","rw")):
            x=PaperMount()
            x.step("register","t")
            for cid in ("a","b"):
                x.step("begin",cid,"t")
                x.step("set_mode",cid,mode)
                x.step("prepare",cid,True)
            x.step("attach","a",first,slot_a)
            if (first,slot_a)==(second,slot_b):
                before=x.state()
                with self.assertRaisesRegex(ValueError,"occupied"):
                    x.step("attach","b",second,slot_b)
                self.assertEqual(x.state(),before)
            else:
                self.assertEqual(x.step("attach","b",second,slot_b),2)
                self.assertEqual(len(x.mounts),2)
            n+=1
        self.assertEqual(n,32)

    def test_live_holder(self):
        for state in ("new","configured","prepared","published"):
            x=PaperMount()
            x.step("register","t")
            x.step("begin","c","t")
            if state!="new":
                x.step("set_mode","c","ro")
            if state in ("prepared","published"):
                x.step("prepare","c",True)
            if state=="published":
                x.step("attach","c","N0","x")
            with self.assertRaisesRegex(ValueError,"holder"):
                x.step("unregister","t")
            if state=="published":
                x.step("detach","N0","x")
            else:
                x.step("drop","c")
            x.step("unregister","t")
            self.assertEqual(x.step("register","t"),2)

    def test_rejections_unchanged(self):
        x=PaperMount()
        x.step("register","t")
        x.step("begin","c","t")
        x.step("set_mode","c","ro")
        before=x.state()
        for command in (("register","t"),("begin","c","t"),("set_mode","c","rw"),
                        ("prepare","c",0),("prepare","c",False),("attach","c","N0","d"),
                        ("detach","N1","na"),("set_mode","unused","ro"),("drop","c","extra")):
            with self.assertRaises(ValueError):
                x.step(*command)
            self.assertEqual(x.state(),before)
        self.assertEqual(x.step("prepare","c",True),1)

    def test_drop_prepared(self):
        x=PaperMount()
        x.step("register","t")
        x.step("begin","c","t")
        x.step("set_mode","c","ro")
        x.step("prepare","c",True)
        x.step("drop","c")
        self.assertFalse(x.contexts)
        self.assertFalse(x.mounts)
        self.assertEqual(x.types,{"t":1})

if __name__=="__main__":
    unittest.main()
