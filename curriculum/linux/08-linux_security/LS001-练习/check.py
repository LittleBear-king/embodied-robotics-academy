"""Pure, offline model. No system credentials, metadata or permissions are read or changed."""
from dataclasses import dataclass, replace
import unittest
ACTIONS={"read","replace","list","append"}
@dataclass(frozen=True)
class Grant:
    actor:str
    obj:str
    action:str
    start:int
    end:int
    revision:int
@dataclass(frozen=True)
class Policy:
    rev:int
    grants:tuple
    available:bool=True
V1=Policy(1,(Grant("viewer","approved","read",0,50,1),Grant("reviewer","draft","replace",0,50,1)))
def decide(p,actor,obj,action,t):
    if not p.available or type(t)!=int or t<0 or action not in ACTIONS:
        return False,"unverified"
    if any((g.actor,g.obj,g.action,g.revision)==(actor,obj,action,p.rev) and g.start<=t<g.end for g in p.grants):
        return True,"matching-grant"
    return False,"no-matching-grant"
def record(p,request):
    allow,reason=decide(p,*request)
    return {"revision":p.rev,"scope":"offline-fixture","allow":allow,"reason":reason}
class Checks(unittest.TestCase):
    def test_matrix(self):
        for req,expect in [(("viewer","approved","read",1),True),(("viewer","draft","read",1),False),(("reviewer","draft","replace",1),True),(("reviewer","approved","replace",1),False)]:
            with self.subTest(req=req): self.assertEqual(decide(V1,*req)[0],expect)
    def test_expiry(self):
        for t,expect in [(0,True),(49,True),(50,False),(-1,False),(True,False)]:
            self.assertEqual(decide(V1,"viewer","approved","read",t)[0],expect)
    def test_action_not_inherited(self):
        for a in ["list","append","replace","READ",""]:
            self.assertFalse(decide(V1,"viewer","approved",a,2)[0])
    def test_recovery(self):
        req=("viewer","approved","read",3)
        revoked=Policy(2,())
        recovered=Policy(3,(Grant("viewer","approved","read",3,50,3),))
        for p,yes in [(V1,True),(revoked,False),(replace(revoked,grants=V1.grants),False),(recovered,True)]:
            self.assertIs(decide(p,*req)[0],yes)
        self.assertFalse(decide(recovered,"reviewer","draft","replace",3)[0])
    def test_unavailable(self):
        self.assertEqual(decide(replace(V1,available=False),"viewer","approved","read",1),(False,"unverified"))
    def test_minimal_record(self):
        self.assertEqual(set(record(V1,("viewer","approved","read",1))),{"revision","scope","allow","reason"})
if __name__=="__main__": unittest.main(verbosity=2)
