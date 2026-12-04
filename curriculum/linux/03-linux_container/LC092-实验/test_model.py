import unittest
from itertools import product
from model import load,replay,dot

D=load()

class Tests(unittest.TestCase):
    def test_fixed(self):
        clean,a=replay(D,D["baseline"])
        odd,b=replay(D,D["adversarial"])
        self.assertEqual(clean,odd)
        self.assertEqual([r[2] for r in a],["taken"]*6)
        self.assertEqual([r[2] for r in b],["taken","foreign","no_edge","guard_denied","guard_unproven","taken","taken","taken"])
        self.assertEqual(replay(D,D["adversarial"][:5])[0],"prepared")
        self.assertEqual(replay(D,D["baseline"]+[D["baseline"][0]])[1][-1][2],"no_edge")
        with self.assertRaises(ValueError):
            replay(D,[["round2","prepare",0]])
        with self.assertRaises(ValueError):
            dot(D["edges"]+[["planned","prepare","active"]])

    def test_prefixes(self):
        names=("prepare","check","adopt","close")
        stages=("planned","prepared","checked","active","closed")
        for x in product(("match","foreign","false","missing"),repeat=4):
            rows=[["round1" if v=="foreign" else "round2",name,
                   None if v=="missing" else v!="false"] for name,v in zip(names,x)]
            accepted=next((i for i,v in enumerate(x) if v!="match"),4)
            state,evidence=replay(D,rows)
            self.assertEqual(state,stages[accepted])
            self.assertEqual(sum(r[2]=="taken" for r in evidence),accepted)

if __name__=="__main__":
    unittest.main()
