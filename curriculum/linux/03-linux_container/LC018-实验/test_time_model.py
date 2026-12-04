import unittest
from time_model import elapsed,fixture,reading

class TimeTests(unittest.TestCase):
    def test_readings(self):
        data=fixture()
        wanted={
            "outer_first":("shifted",40), "shift_first":("shifted",140),
            "shift_boot":("shifted",351), "outer_wall":("unchanged-by-offset",900),
            "shift_wall":("unchanged-by-offset",900), "partial_clock":("missing-offset",None),
            "other_clock":("out-of-model",None), "missing_sample":("missing-sample",None),
            "foreign_boot":("unknown-identity",None)
        }
        self.assertEqual(set(wanted),set(data["reads"]))
        for name,query in data["reads"].items():
            with self.subTest(name=name):
                self.assertEqual(reading(data,query),wanted[name])

    def test_pairs(self):
        data=fixture()
        wanted={
            "outer_delta":("elapsed",7), "shift_delta":("elapsed",7),
            "boot_delta":("elapsed",15), "mixed_views":("incompatible-pair",None),
            "mixed_clocks":("incompatible-pair",None), "mixed_epochs":("incompatible-pair",None),
            "wall_as_elapsed":("not-elapsed-model",None), "reversed":("reversed-samples",None),
            "incomplete":("missing-reading",None)
        }
        self.assertEqual(set(wanted),set(data["pairs"]))
        for name,query in data["pairs"].items():
            with self.subTest(name=name):
                self.assertEqual(elapsed(data,query),wanted[name])

    def test_fixed_offsets_cancel(self):
        data=fixture()
        pair=data["pairs"]["shift_delta"]
        for offset in (0,20,100,700):
            data["views"]["shift"]["steady"]["monotonic"]=offset
            self.assertEqual(elapsed(data,pair),("elapsed",7))
