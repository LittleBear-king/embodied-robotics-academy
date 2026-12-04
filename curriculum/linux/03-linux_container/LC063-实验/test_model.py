from itertools import permutations
import unittest
from model import decide,examples,load


class Checks(unittest.TestCase):
    def test_fixed(self):
        for c,tables in examples():
            with self.subTest(case=c["name"]):
                self.assertEqual(decide(tables,c["scope"],c["dst"]),tuple(c["expect"]))

    def test_grid_using_intervals(self):
        tables=load()["tables"]
        for n in range(256):
            addr=f"192.0.2.{n}"
            hall=("local","192.0.2.9/32",None) if n==9 else (
                ("edge","192.0.2.0/26","near") if n<64 else ("edge","192.0.2.0/24","broad"))
            lab={9:("edge","192.0.2.9/32","other-side"),70:("local","192.0.2.70/32",None)}
            self.assertEqual(decide(tables,"hall",addr),hall)
            self.assertEqual(decide(tables,"lab",addr),lab.get(n,("no-route",None,None)))

    def test_row_order(self):
        rows=load()["tables"]["hall"]
        for order in permutations(rows):
            self.assertEqual(decide({"hall":order},"hall","192.0.2.63"),("edge","192.0.2.0/26","near"))


if __name__=="__main__":
    unittest.main()
