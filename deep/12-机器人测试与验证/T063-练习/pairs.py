"""Paper-only matched pairs and stratified rates; no devices, field data or causal claim."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


COUNTS={"easy":((9,10),(80,100)),"hard":((20,100),(1,10))}


@dataclass(frozen=True)
class Run:
    site: str
    seed: int
    condition: str
    good: bool | None


def pairs(rows):
    if len({(r.site,r.seed,r.condition) for r in rows})!=len(rows) or any(
        r.site not in COUNTS or type(r.seed) is not int or r.condition not in ("old","new")
        or (r.good is not None and type(r.good) is not bool) for r in rows
    ):
        raise ValueError("invalid run identity")
    d={(r.site,r.seed,r.condition):r.good for r in rows}
    complete,missing={},[]
    for site,seed in sorted({(r.site,r.seed) for r in rows}):
        a,b=(d.get((site,seed,c)) for c in ("old","new"))
        if a is None or b is None:
            missing.append((site,seed))
        else:
            complete[(site,seed)]=int(b)-int(a)
    return complete,tuple(missing)


def groups():
    by_site={s:tuple(Q(k,n) for k,n in counts) for s,counts in COUNTS.items()}
    total=tuple(Q(sum(counts[i][0] for counts in COUNTS.values()),
                  sum(counts[i][1] for counts in COUNTS.values())) for i in (0,1))
    fair=tuple(sum(rates[i] for rates in by_site.values())/2 for i in (0,1))
    return by_site,total,fair


ROWS=(
    Run("easy",3,"old",True),Run("easy",3,"new",False),
    Run("hard",3,"old",False),Run("hard",3,"new",True),
    Run("hard",5,"old",True),Run("hard",5,"new",True),
    Run("easy",7,"old",True),Run("easy",7,"new",None),
)


class Checks(unittest.TestCase):
    def test_reverse_by_same_mix(self):
        by,pool,same=groups()
        self.assertEqual(pool,(Q(29,110),Q(81,110)))
        self.assertEqual(same,(Q(11,20),Q(9,20)))
        self.assertTrue(all(b<a for a,b in by.values()))
        self.assertGreater(pool[1],pool[0])

    def test_old_mix_decomposition(self):
        by,pool,_=groups()
        counterfactual=Q(1,11)*by["easy"][1]+Q(10,11)*by["hard"][1]
        self.assertEqual(counterfactual,Q(18,110))
        self.assertEqual((counterfactual-pool[0],pool[1]-counterfactual),
                         (Q(-1,10),Q(63,110)))
        self.assertEqual(sum((counterfactual-pool[0],pool[1]-counterfactual)),Q(52,110))

    def test_distinct_site_same_seed(self):
        d,m=pairs(ROWS)
        self.assertEqual(d,{("easy",3):-1,("hard",3):1,("hard",5):0})
        self.assertEqual(m,(("easy",7),))
        self.assertEqual(pairs(ROWS[::-1]),(d,m))

    def test_missing_does_not_equal_failure(self):
        self.assertNotIn(("easy",7),pairs(ROWS)[0])
        filled=ROWS[:-1]+(replace(ROWS[-1],good=False),)
        self.assertEqual(pairs(filled)[0][("easy",7)],-1)
        self.assertEqual(pairs(ROWS[:-1]),pairs(ROWS))

    def test_wrong_identity(self):
        with self.assertRaises(ValueError):
            pairs(ROWS+ROWS[:1])
        with self.assertRaises(ValueError):
            pairs((Run("unknown",0,"old",True),))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print("strata, received mixture, equal mixture:",groups())
        print("paired differences and unavailable pairs:",pairs(ROWS))
    else:
        sys.exit("use --test or no argument")
