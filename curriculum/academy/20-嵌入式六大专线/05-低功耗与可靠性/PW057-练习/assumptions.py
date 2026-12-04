from dataclasses import dataclass, replace
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Row:
    task: str
    endpoint: str
    temp: int
    mechanism: str | None
    supported: bool
    duration: F


@dataclass(frozen=True)
class Model:
    task: str
    endpoint: str
    mechanism: str
    domain: tuple
    factors: tuple


def project(source, target, model):
    if ((source.task,source.endpoint)!=(model.task,model.endpoint) or
            (target.task,target.endpoint)!=(model.task,model.endpoint)):
        return "blocked-context",None
    lo,hi=model.domain
    if lo>hi:
        raise ValueError("invalid domain")
    if not all(lo<=x.temp<=hi for x in (source,target)):
        return "blocked-domain",None
    if not all(x.supported and x.mechanism for x in (source,target)):
        return "blocked-evidence",None
    if any(x.mechanism!=model.mechanism for x in (source,target)):
        return "blocked-mechanism",None
    table=dict(model.factors)
    if len(table)!=len(model.factors) or any(F(v)<=0 for v in table.values()):
        raise ValueError("invalid factor table")
    if source.temp not in table or target.temp not in table:
        return "blocked-factor",None
    if F(source.duration)<=0:
        raise ValueError("invalid exposure")
    return "synthetic-only",F(source.duration)*F(table[source.temp])/F(table[target.temp])


M=Model("cycle-v1","limit-v1","M1",(0,4),((0,1),(2,2),(4,4)))
SOURCE=Row("cycle-v1","limit-v1",4,"M1",True,F(3))
TARGET=Row("cycle-v1","limit-v1",0,"M1",True,F(0))


class Tests(unittest.TestCase):
    def test_projection(self):
        self.assertEqual(project(SOURCE,TARGET,M),("synthetic-only",12))
        self.assertEqual(project(SOURCE,replace(TARGET,temp=2),M),("synthetic-only",6))
        self.assertEqual(project(SOURCE,replace(TARGET,temp=4),M),("synthetic-only",3))

    def test_guards(self):
        for row,expected in ((replace(TARGET,temp=5),"blocked-domain"),
                             (replace(TARGET,temp=1),"blocked-factor"),
                             (replace(TARGET,mechanism="M2"),"blocked-mechanism"),
                             (replace(TARGET,supported=False),"blocked-evidence"),
                             (replace(TARGET,mechanism=None),"blocked-evidence"),
                             (replace(TARGET,task="cycle-v2"),"blocked-context"),
                             (replace(TARGET,endpoint="limit-v2"),"blocked-context")):
            self.assertEqual(project(SOURCE,row,M),(expected,None))

    def test_invalid_parameters(self):
        for model in (replace(M,domain=(4,0)),replace(M,factors=((0,0),(4,4))),
                      replace(M,factors=M.factors+(M.factors[0],))):
            with self.assertRaises(ValueError):
                project(SOURCE,TARGET,model)
        with self.assertRaises(ValueError):
            project(replace(SOURCE,duration=0),TARGET,M)


if __name__=="__main__":
    unittest.main(verbosity=2)
