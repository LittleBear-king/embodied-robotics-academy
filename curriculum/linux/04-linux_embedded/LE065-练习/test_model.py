import itertools
import unittest
from fractions import Fraction
from model import fixture, matrix, normalize, release

class EvidenceTest(unittest.TestCase):
    def test_fixtures(self):
        keys = ["old-native","old-export","new-read","old-rewrite"]
        expected = {
            "old":"pppp", "exact":"rppr", "granular":"rrpr", "extension":"rrpr",
            "missing":"pppp", "unbound":"uuuu", "wrong":"rrrr"
        }
        short = {"pass":"p","reject":"r","unknown":"u"}
        for c in fixture()["cards"]:
            got=matrix(c)
            self.assertEqual("".join(short[got[k]] for k in keys),expected[c["id"]])

    def test_independent_image(self):
        offsets=[None,*range(-4,5)]
        old_image={(None if d is None else Fraction(d,10), Fraction(i,4), False)
                   for d,i in itertools.product(offsets,range(1,5))}
        levels=[24,25,26,49,50,51,74,75,76,99,100]
        for x,i,e in itertools.product([None,*range(-400,401)],levels,[True,False]):
            card=dict(schema=2,unit="milli",offset=x,level=i,binding=True,extension=e)
            point=(None if x is None else Fraction(x,1000), Fraction(i,100),e)
            self.assertEqual(matrix(card)["old-export"]=="pass", point in old_image)

    def test_governance_truth_cards(self):
        req=fixture()["release"]
        for facts in itertools.product([True,False,None],repeat=len(req)):
            counts=(facts.count(True), facts.count(False))
            want="pass" if counts[0]==len(req) else ("reject" if counts[1] else "unknown")
            self.assertEqual(release(req,dict(zip(req,facts))),want)

    def test_strict_inputs(self):
        card=fixture()["cards"][0]
        for change in ({"offset":True},{"level":False},{"schema":True},{"extension":1},
                       {"offset":901},{"level":0},{"schema":3},{"binding":1}):
            self.assertEqual(normalize(card|change),("reject",None))
        self.assertEqual(normalize(card|{"offset":900}),("pass",(90000,75,False)))

    def test_missing_is_not_zero(self):
        card=fixture()["cards"][4]
        a=normalize(card)
        b=normalize(card|{"offset":0})
        self.assertEqual(a,("pass",(None,25,False)))
        self.assertEqual(b,("pass",(0,25,False)))
        self.assertNotEqual(a,b)

    def test_release_scope(self):
        req=fixture()["release"]
        self.assertEqual(release(req,dict(zip(req,(True,True,True,1)))),"reject")
        self.assertEqual(release(req,{"bound":True,"new_verified":True,"old_verified":True,
                                      "other_committed":True}),"reject")
        self.assertEqual(release(req,{x:True for x in req[:-1]}),"unknown")
