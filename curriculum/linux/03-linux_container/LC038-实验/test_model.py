from itertools import permutations
import json
from pathlib import Path
import unittest
from model import cases,create,encode,digest, replay

class Verify(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),9)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_all_order_permutations(self):
        d=json.loads(Path(__file__).with_name("cases.json").read_text())
        seqs=list(permutations(d["layers"]))
        d["manifests"]=[[str(ix),"basic",order] for ix,order in enumerate(seqs)]
        store,manifests,_=create(d)
        self.assertEqual(len({a[1] for a in manifests.values()}),6)
        for ix,order in enumerate(seqs):
            tree=replay(store,manifests[str(ix)])
            self.assertEqual(tree["/studio/card"],d["layers"][order[-1]]["/studio/card"])
            self.assertEqual(tree["/studio/guide"],"stay")

    def test_digest_bytes_not_data_structure(self):
        self.assertNotEqual(digest('{"a":1}'),digest('{ "a":1}'))
        self.assertEqual(encode({"d":2,"a":1}),encode({"a":1,"d":2}))
