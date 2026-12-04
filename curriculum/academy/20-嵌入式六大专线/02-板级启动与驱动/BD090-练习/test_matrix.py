import unittest
from dataclasses import replace
from itertools import product
from matrix_model import Receipt, matrix

ORDER = (("pine","start"),("pine","return"),("sand","start"),("sand","return"))
KINDS = ("static","normal","rejection")

def receipt(cell, kind, answer):
    board, scene = cell
    return Receipt(board, scene, "abstract-one", "p1" if board == "pine" else "s1",
                   kind, answer)

def complete():
    return tuple(receipt(cell, kind, True)
                 for cell in ORDER for kind in (KINDS if cell != ("sand","return") else ("rejection",)))

class Review(unittest.TestCase):
    def test_named_matrix(self):
        start, first_return, sand, last = ORDER
        values = tuple(receipt(start, k, True) for k in KINDS) + (
            receipt(first_return,"static",True), receipt(first_return,"normal",True),
            receipt(sand,"static",True), receipt(sand,"normal",False),
            receipt(last,"rejection",True))
        self.assertEqual(matrix(values), ("address_failures",(
            (start,"offline_pass",(),()),
            (first_return,"pending",("rejection",),()),
            (sand,"failed",("rejection",),("normal",)),
            (last,"excluded_verified",(),()))))
        self.assertEqual(matrix(complete())[0],"ready_for_offline_review")

    def test_independent_worlds(self):
        keys = tuple((cell, k) for i,cell in enumerate(ORDER)
                     for k in (KINDS if i < 3 else ("rejection",)))
        totals = [0,0,0]
        local = []
        for subset in (range(3),range(3,6),range(6,9),range(9,10)):
            oracle = {}
            for pattern in product((None,False,True),repeat=len(subset)):
                options = [w for w in product((False,True),repeat=len(subset))
                           if all(p is None or p == v for p,v in zip(pattern,w))]
                endings = {all(w) for w in options}
                label = ({frozenset((True,)):"offline_pass", frozenset((True,False)):"pending",
                          frozenset((False,)):"failed"})[frozenset(endings)]
                if len(subset) == 1:
                    label = {"offline_pass":"excluded_verified","pending":"excluded_unchecked",
                             "failed":"failed"}[label]
                oracle[pattern] = label
            local.append(oracle)
        for entries in product(*local):
            pattern = tuple(item for row in entries for item in row)
            records = tuple(receipt(cell, kind, flag)
                            for (cell, kind),flag in zip(keys,pattern) if flag is not None)
            reading = matrix(records)
            labels = [lookup[p] for lookup,p in zip(local,entries)]
            self.assertEqual([row[1] for row in reading[1]], labels)
            # All independent cell completions combine by direct conjunction.
            possible = {all(w) for w in product(*(
                (False,) if x == "failed" else
                (False,True) if x in ("pending","excluded_unchecked") else (True,)
                for x in labels))}
            oracle = {frozenset((False,)):"address_failures",
                      frozenset((True,False)):"await_evidence",
                      frozenset((True,)):"ready_for_offline_review"}[frozenset(possible)]
            self.assertEqual(reading[0], oracle)
            totals[("address_failures","await_evidence","ready_for_offline_review").index(oracle)] += 1
        self.assertEqual(totals,[58025,1023,1])

    def test_scoped_negatives(self):
        for bad in (list(complete()), complete() + complete()[:1],
                    (replace(complete()[0],schema="s1"),),
                    (replace(complete()[0],driver="other"),),
                    (replace(complete()[0],met=1),),
                    (receipt(("sand","return"),"normal",True),)):
            with self.assertRaises(ValueError):
                matrix(bad)

    def test_excluded_not_passed(self):
        g = complete()
        self.assertEqual(matrix(tuple(reversed(g))),matrix(g))
        self.assertEqual(matrix(g[:-1])[1][-1][1],"excluded_unchecked")
        self.assertEqual(matrix(g[:-1] + (replace(g[-1],met=False),))[1][-1][1],"failed")
        self.assertEqual(matrix(g)[1][-1][1],"excluded_verified")

if __name__ == "__main__":
    unittest.main()
