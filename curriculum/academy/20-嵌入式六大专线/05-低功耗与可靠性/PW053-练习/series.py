from fractions import Fraction as F
from math import prod
import unittest


def series(marginals, *, model="bounds"):
    p=tuple(map(F,marginals))
    if not p or any(x<0 or x>1 for x in p):
        raise ValueError("invalid marginals")
    if model=="bounds":
        return max(F(0),sum(p)-len(p)+1),min(p)
    if model=="independent":
        return prod(p)
    raise ValueError("unknown model")


def joint(ids, rows, *, required):
    ids=tuple(ids)
    ix={k:i for i,k in enumerate(ids)}
    required=tuple(required)
    if not ids or len(ix)!=len(ids) or not all(ids) or not required or len(set(required))!=len(required):
        raise ValueError("invalid task or component IDs")
    if any(k not in ix for k in required):
        raise ValueError("unknown component")
    counts=[F(0) for _ in ids]
    total=ok=F(0)
    seen=set()
    for flags,w in rows:
        flags=tuple(flags)
        w=F(w)
        if (len(flags)!=len(ids) or any(type(x) is not int or x not in (0,1) for x in flags)
            or flags in seen or w<0):
            raise ValueError("invalid joint atom")
        seen.add(flags)
        total+=w
        for j,v in enumerate(flags):
            counts[j]+=v*w
        if all(flags[ix[k]] for k in required):
            ok+=w
    if total!=1:
        raise ValueError("mass must equal one")
    return tuple(counts),ok


IDS=("A","B")
INDEP=[((1,1),"81/100"),((1,0),"9/100"),((0,1),"9/100"),((0,0),"1/100")]
SHARED=[((1,1),"9/10"),((0,0),"1/10")]
DISJOINT=[((1,1),"4/5"),((1,0),"1/10"),((0,1),"1/10")]


class Tests(unittest.TestCase):
    def test_same_marginals(self):
        p=(F(9,10),)*2
        for rows,q in ((INDEP,"81/100"),(SHARED,"9/10"),(DISJOINT,"4/5")):
            self.assertEqual(joint(IDS,rows,required=IDS),(p,F(q)))
        self.assertEqual(series(p),(F(4,5),F(9,10)))
        self.assertEqual(series(p,model="independent"), F(81,100))

    def test_structure(self):
        self.assertEqual(joint(IDS,DISJOINT,required=("A",))[1],F(9,10))
        parity=[((0,0,0),"1/4"),((1,1,0),"1/4"),((1,0,1),"1/4"),((0,1,1),"1/4")]
        self.assertEqual(joint(("A","B","C"),parity,required=IDS)[1],F(1,4))
        self.assertEqual(joint(("A","B","C"),parity,required=("A","B","C"))[1],0)

    def test_invalid(self):
        for rows in (INDEP[:-1],INDEP+[INDEP[0]], [((1,2),1)],
                     [((1,1),2),((0,0),-1)]):
            with self.assertRaises(ValueError):
                joint(IDS,rows,required=IDS)
        with self.assertRaises(ValueError):
            joint(IDS,INDEP,required=("Z",))
        with self.assertRaises(ValueError):
            series(["5/4"])
        with self.assertRaises(ValueError):
            series(["1/2"],model="inferred")


if __name__ == "__main__":
    unittest.main(verbosity=2)
