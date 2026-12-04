from itertools import permutations,product
import unittest
from model import inspect,load,examples


class Boundary(unittest.TestCase):
    def test_fixed(self):
        for f,rows in examples():
            with self.subTest(case=f["name"]):
                self.assertEqual(inspect(rows,f.get("source","A")),tuple(f["expect"]))

    def test_permutations(self):
        for rows in permutations(load()["base"]):
            self.assertEqual(inspect(rows,"A"),("eligible","B","cross"))
            self.assertNotEqual(inspect(rows,"A")[1],"C")

    def test_link_matrix(self):
        expected={("up","up"):"eligible",("up","unknown"):"unknown-link",
                  ("unknown","up"):"unknown-link",("unknown","unknown"):"unknown-link"}
        for x,y,d in product(("up","down","unknown"),("up","down","unknown"),("hall","lab")):
            rows=[["A","hall","front","B",8,x],["B",d,"rear","A",8,y]]
            placement="inside" if d=="hall" else "cross"
            self.assertEqual(inspect(rows,"A"),(expected.get((x,y),"blocked"),"B",placement))
            self.assertEqual(inspect(rows,"B"),(expected.get((x,y),"blocked"),"A",placement))


if __name__=="__main__":
    unittest.main()
