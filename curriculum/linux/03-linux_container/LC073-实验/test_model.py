from itertools import permutations,product
import unittest
from model import inspect,load,examples


class Cases(unittest.TestCase):
    def test_fixed(self):
        for c,rows in examples():
            self.assertEqual(inspect(rows,c["query"]),c["expect"],c["name"])

    def test_every_span(self):
        rows=load()["regions"]
        plain=[None]*64
        types={}
        for name,beg,length,kind,_ in rows:
            plain[beg:beg+length]=[name]*length
            types[name]=kind
        for i,j in product(range(64),range(1,65)):
            segment=plain[i:i+j]
            a=segment[0]
            expected=(["invalid-query",None] if len(segment)!=j else
                      ["cross-edge",a] if len(set(segment))!=1 else
                      [types[a],a] if a else ["unlisted",None])
            self.assertEqual(inspect(rows,[i,j]),expected)

    def test_order(self):
        for rows in permutations(load()["regions"]):
            self.assertEqual(inspect(rows,[32,16]),["ram","upper"])


if __name__=="__main__":
    unittest.main()
