from fractions import Fraction
import json
from itertools import product
from pathlib import Path
import unittest

from model import extract


def card(width=None,track=None,left=None,right=None,frame="axle-mid"):
    return dict(width=width,track=track,left=left,right=right,frame=frame)


class Drawing(unittest.TestCase):
    def test_fixed(self):
        rows = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
        results = [extract(row) for row in rows]
        self.assertEqual([r["geometry"] for r in results],[
           "paper-complete","paper-complete","paper-complete","geometry-conflict","pending","pending"])
        self.assertEqual([r["wheel_scale"] for r in results],["pending","paper-complete"]+["pending"]*4)
        self.assertEqual(results[1]["fields"]["width"]["normalized_mm"],"300")
        self.assertEqual(results[1]["fields"]["right"]["normalized_mm"],"192")
        self.assertEqual(results[3]["fields"]["track"]["normalized_mm"],"240")
        self.assertEqual(results[4]["fields"]["track"]["status"],"wrong-edition")
        self.assertEqual(results[0]["fields"]["left"]["normalized_mm"],None)

    def test_independent_unit_ratios(self):
        checked = 0
        # Compare in metres through an independent denominator form.
        for n,d,unit,divisor in ((n,d,u,q) for n,d,(u,q) in
                               product(range(1,9),range(1,7),(("m",1),("cm",100),("mm",1000)))):
            a = [n,d,unit,"paper-observed","A"]
            r = extract(card(left=a,right=a))
            f = Fraction(r["fields"]["left"]["normalized_mm"])
            self.assertEqual(f / 1000,Fraction(n,d*divisor))
            self.assertEqual(r["wheel_scale"],"paper-complete")
            self.assertEqual(r["actual_calibration"],"not-run")
            self.assertIs(r["permits_real_action"],False)
            checked += 1
        self.assertEqual(checked,144)

    def test_independent_geometry_and_sources(self):
        # Expected effective eligible value is declared with each option instead of normalizing in the oracle.
        variants = (
            (None,None,None),([20,1,"cm","paper-drawing","A"],200,None),
            ([240,1,"mm","paper-observed","A"],240,240),
            ([1,3,"m","paper-observed","B"],None,None),
            ([10,1,"cm","paper-assumed","A"],None,None)
        )
        checked = 0
        for frame,options in product((None,"axle-mid"),product(variants,repeat=4)):
            records=[x[0] for x in options]
            g=[x[1] for x in options[:2]]
            w=[x[2] for x in options[2:]]
            status=("pending" if None in [frame,*g] else "paper-complete" if g[0]>g[1] else "geometry-conflict")
            r=extract(card(*records,frame=frame))
            self.assertEqual(r["geometry"],status)
            self.assertEqual(r["wheel_scale"],"pending" if None in [frame,*w] else "paper-complete")
            self.assertIs(r["permits_real_action"],False)
            checked+=1
        self.assertEqual(checked,1250)

    def test_schema(self):
        for value in ([1,0,"mm","paper-observed","A"],[True,1,"mm","paper-observed","A"],
                      [1,1,"inch","paper-observed","A"],[0,1,"cm","paper-drawing","A"],[2,3,"mm"]):
            with self.subTest(value=value),self.assertRaises(ValueError):
                extract(card(track=value))
