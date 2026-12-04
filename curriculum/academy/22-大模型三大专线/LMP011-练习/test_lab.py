import unittest
from lab import *
class Mappings(unittest.TestCase):
    def test_fixture(self):self.assertEqual(totals(parse(FIXTURE)),dict(Size=36,Rss=24,Pss=20,Anonymous=16,Private_Dirty=16))
    def test_file_and_anonymous_not_disjoint_labels(self):
        a=parse(FIXTURE)[2]; self.assertTrue(a["name"]); self.assertEqual(a["Anonymous"],4)
    def test_missing_is_not_zero(self):self.assertIsNone(totals(parse("1000-2000 r--p 0 00:00 0"))["Pss"])
    def test_file_path_spaces(self):self.assertEqual(parse(FIXTURE)[0]["name"],"/toy weights")
    def test_ignore_other_numeric_fields(self):
        rows=parse(FIXTURE+"RssExotic: 21 kB\n"); self.assertEqual(rows,parse(FIXTURE))
    def test_rollup_no_double_counts(self):self.assertEqual(sum(x["Rss"] for x in parse(FIXTURE)),24)
if __name__=="__main__":unittest.main()
