from itertools import permutations,product
import unittest
from model import replay,load


class Cases(unittest.TestCase):
    def test_fixed(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=replay(f)
                self.assertEqual([r["claim"],r["recovered"]],f["expect"])

    def test_every_order_cut_and_result(self):
        for order,with_content,with_name in product(permutations(("content","publish","directory")),
                                                    (False,True),(False,True)):
            steps=[(kind, "ok" if (with_content if kind=="content" else with_name) else "error")
                   for kind in order]
            for end in range(4):
                prefix=order[:end]
                data=with_content and "content" in prefix
                name=with_name and "directory" in prefix and "publish" in prefix[:prefix.index("directory")]
                expected=("fresh","new") if data and name else (
                    ("different","old") if not(data or name) else ("unproved","unproved"))
                r=replay(dict(wanted="new",rows=[("write","new"),("accept",None),*steps[:end],("cut",None),*steps[end:]]))
                self.assertEqual((r["claim"],r["recovered"]),expected)

    def test_cannot_accept_unwritten(self):
        with self.assertRaises(ValueError):
            replay(dict(wanted="new",rows=[("accept",None)]))


if __name__=="__main__":
    unittest.main()
