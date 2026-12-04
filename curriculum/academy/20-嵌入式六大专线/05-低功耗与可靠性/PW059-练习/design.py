from collections import defaultdict
from fractions import Fraction as F
import unittest


def summarize(records, *, same_variance=False, independent_clusters=False, rho=None):
    """Rows: (stratum, machine, environment, run). Means equally weight runs."""
    if rho is not None and not 0 <= F(rho) <= 1:
        raise ValueError("invalid ICC")
    machines = {}
    environments = defaultdict(set)
    strata = defaultdict(set)
    seen = set()
    for layer, machine, env, run in records:
        if not all((layer, machine, env, run)) or run in seen:
            raise ValueError("missing or duplicate identity")
        seen.add(run)
        if machine in machines and machines[machine] != layer:
            raise ValueError("this design nests each machine in one stratum")
        machines[machine] = layer
        environments[env].add(machine)
        strata[layer].add(machine)
    if not seen:
        raise ValueError("empty design")
    return {"runs":len(seen), "machines":len(machines),
            "layers":{k:len(v) for k,v in strata.items()},
            "cross_machine_environment":any(len(v)>1 for v in environments.values()),
            "supported_model":same_variance and independent_clusters and rho is not None
                              and not any(len(v)>1 for v in environments.values())}


def effect(sizes, rho):
    sizes=tuple(sizes)
    rho=F(rho)
    if not sizes or any(type(n) is not int or n<=0 for n in sizes) or not 0<=rho<=1:
        raise ValueError("invalid sizes or ICC")
    n=sum(sizes)
    d=1+rho*(F(sum(k*k for k in sizes),n)-1)
    return d,F(n)/d


class Tests(unittest.TestCase):
    def test_balanced(self):
        self.assertEqual(effect([4]*3,"1/2"),(F(5,2),F(24,5)))
        self.assertEqual(effect([4]*3,0),(1,12))
        self.assertEqual(effect([4]*3,1),(4,3))

    def test_unbalanced(self):
        self.assertEqual(effect([8,2,2],"1/2"),(F(7,2),F(24,7)))
        self.assertEqual(effect([8,2,2],1),(6,2))
        for sizes,rho in (([],0),([0],0),([2],"-1/10")):
            with self.assertRaises(ValueError):
                effect(sizes,rho)

    def test_gate(self):
        data=[("cool","m1","e1","a"),("cool","m1","e1","b"),("warm","m2","e2","c")]
        self.assertFalse(summarize(data)["supported_model"])
        f=dict(same_variance=True,independent_clusters=True,rho=0)
        self.assertTrue(summarize(data,**f)["supported_model"])
        data[-1]=("warm","m2","e1","c")
        self.assertFalse(summarize(data,**f)["supported_model"])
        with self.assertRaises(ValueError):
            summarize(data+[data[0]])


if __name__=="__main__":
    unittest.main(verbosity=2)
