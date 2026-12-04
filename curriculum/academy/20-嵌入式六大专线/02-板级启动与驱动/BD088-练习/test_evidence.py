from itertools import product
import unittest
from evidence_model import Claim, decide

class Review(unittest.TestCase):
    def test_source_cases(self):
        cap = Claim("chip.alpha", "alpha", "silicon", True)
        board = Claim("manual.alpha", "alpha", "board", False)
        stray = Claim("manual.beta", "beta", "board", True)
        self.assertEqual(decide("alpha",(cap,board,stray)), ("excluded",(
            ("silicon","supported",(),("chip.alpha",)),
            ("board","excluded",("manual.alpha",),()),
            ("config","unresolved",(),()))))
        dispute = Claim("errata.alpha", "alpha", "silicon", False)
        grade, rows = decide("alpha",(cap,board,dispute,stray,cap))
        self.assertEqual(grade,"conflict")
        self.assertEqual(rows[0],("silicon","conflict",("errata.alpha",),("chip.alpha",)))
        self.assertEqual(rows[1][1],"excluded")

    def test_world_oracle(self):
        layers = ("silicon","board","config")
        universe = tuple(product((False,True), repeat=3))
        options = ((), (True,), (False,), (True,False))
        counts = {key:0 for key in ("conflict","excluded","unresolved","supported")}
        assessed = 0
        for masks in product(options, repeat=3):
            for scope in ("alpha","beta"):
                cards = tuple(Claim(f"{i}:{polarity}",scope,layer,polarity)
                              for i,(layer,mask) in enumerate(zip(layers,masks))
                              for polarity in mask)
                outsider = "beta" if scope == "alpha" else "alpha"
                noise = tuple(Claim(f"outside:{layer}:{p}", outsider,layer,p)
                              for layer,p in product(layers,(True,False)))
                possible = [world for world in universe if all(set(mask) <= {v}
                            for mask,v in zip(masks,world))]
                statement = {all(world) for world in possible}
                oracle = {frozenset():"conflict", frozenset((False,)):"excluded",
                          frozenset((True,)):"supported",
                          frozenset((True,False)):"unresolved"}[frozenset(statement)]
                got = decide(scope,cards + noise)
                self.assertEqual(got[0],oracle)
                self.assertEqual(got,decide(scope,tuple(reversed(cards)) + cards))
                counts[oracle] += 1
                assessed += 1
        self.assertEqual(assessed,128)
        self.assertEqual(counts,{"conflict":74,"excluded":38,"unresolved":14,"supported":2})

    def test_all_support_bound(self):
        rows = tuple(Claim(layer,"alpha",layer,True) for layer in ("silicon","board","config"))
        self.assertEqual(decide("alpha",rows)[0],"supported")
        self.assertEqual(decide("beta",rows)[0],"unresolved")

    def test_rejected_ids(self):
        row = Claim("same","alpha","board",True)
        for bad in ([row], (row,Claim("same","alpha","board",False)),
                    (Claim("x","alpha","board",1),), (Claim("y","gamma","board",True),),
                    (Claim("z","alpha","run",True),)):
            with self.assertRaises(ValueError):
                decide("alpha",bad)

if __name__ == "__main__":
    unittest.main()
