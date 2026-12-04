from itertools import combinations,product
import unittest
from model import card,fixture,run

class Invariants(unittest.TestCase):
    def setUp(self):
        self.f=fixture()

    def seq(self,word):
        return [card(self.f,x) for x in word]

    def test_reference(self):
        f=self.f
        a=run(f,self.seq(["begin","health","fail","confirm","publish"]))
        self.assertEqual((a["active"],a["phase"],a["actual_run"]),("A","rollback",False))
        b=run(f,self.seq(["begin","health","confirm"]))
        self.assertEqual((b["active"],b["selection"]),("A","B-trial"))

    def test_independent_prefix_grid(self):
        target=("begin","health","confirm","publish")
        for word in product((*target,"fail"),repeat=6):
            stop=word.index("fail") if "fail" in word else len(word)
            succeeded=any(tuple(word[i] for i in idx)==target
                          for idx in combinations(range(stop),len(target)))
            result=run(self.f,self.seq(word))
            self.assertEqual(result["active"],"B" if succeeded else "A")
            self.assertEqual(result["history"].count("published"),int(succeeded))

    def test_one_foreign_field(self):
        for field in ("ticket","candidate","target","delivery","role"):
            cs=self.seq(["begin","health","confirm","publish"])
            cs[2][field]="foreign"
            r=run(self.f,cs)
            self.assertEqual((r["active"],r["history"][2:]),("A",["ignored","not-eligible"]))

    def test_bad_fallback(self):
        r=run(self.f|dict(fallback_qualified=False),self.seq(["begin","health","fail"]))
        self.assertEqual((r["active"],r["phase"],r["selection"]),("A","isolated","unavailable"))

    def test_late_failure_is_different(self):
        r=run(self.f,self.seq(["begin","health","confirm","publish","fail"]))
        self.assertEqual((r["active"],r["phase"],r["history"][-1]),("B","published","closed"))

    def test_publish_once(self):
        r=run(self.f,self.seq(["begin","health","confirm","publish","publish"]))
        self.assertEqual(r["history"].count("published"),1)
