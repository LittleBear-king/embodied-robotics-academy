import json
import unittest
from fixtures import BOM
from paper_bom import review


class PaperBomTest(unittest.TestCase):
    def fixture(self):
        return json.loads(BOM)

    def test_only_paper_approved_in_total(self):
        d=review(self.fixture())
        self.assertEqual(d["paper_baseline_total"],"21.60")
        self.assertEqual(d["paper_approved"]["housing"]["line_cost"],"6.50")
        self.assertFalse(d["purchase_approved"])
        self.assertFalse(d["physical_substitution_approved"])

    def test_exact_candidate_delta_and_missing_price(self):
        d=review(self.fixture())
        self.assertEqual(d["candidates"]["C-drive-r3"]["paper_delta"],"-2.50")
        self.assertEqual(d["candidates"]["C-drive-r3"]["review_needed"],["electrical","firmware","test"])
        self.assertIsNone(d["candidates"]["C-housing-r5"]["paper_delta"])

    def test_rejected_retained_not_candidate(self):
        d=review(self.fixture())
        self.assertNotIn("X-bearing-old",d["candidates"])
        self.assertTrue(d["rejected"]["X-bearing-old"]["excluded_from_baseline"])

    def test_no_silent_promotion_or_missing_slot(self):
        p=self.fixture()
        p["parts"][3]["status"]="approved"
        with self.assertRaisesRegex(ValueError,"one paper baseline"):
            review(p)
        p=self.fixture()
        del p["parts"][2]
        with self.assertRaisesRegex(ValueError,"one paper baseline"):
            review(p)

    def test_quantity_and_missing_review(self):
        for key,v in (("count",2),("impacts",[]),("count",True)):
            p=self.fixture()
            p["parts"][3][key]=v
            with self.assertRaises(ValueError):
                review(p)

    def test_permutation_and_duplicate_identity(self):
        p=self.fixture()
        p["parts"].reverse()
        self.assertEqual(review(p),review(self.fixture()))
        p["parts"].append(p["parts"][0])
        with self.assertRaisesRegex(ValueError,"identity"):
            review(p)
