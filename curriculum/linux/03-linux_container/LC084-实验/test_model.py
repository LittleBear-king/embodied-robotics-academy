from itertools import permutations,product
import unittest
from model import assess,load,recovered

D=load()
P,E=D["policy"],D["events"]
ID=P["identity"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        for row,want in zip(D["requests"],("complete","controlled_denial","unproven:policy",
                                         "unexpected_denial","unproven:business")):
            self.assertEqual(assess(P,row,E),want)
        self.assertEqual(assess(P,("p2","edit-master"),E+[
            ["p2",ID,"business","completed"]]),"conflict")
        self.assertEqual(assess(P,("p2","edit-master"),E+[
            ["p2",ID,"policy","blocked"]]),"conflict")
        with self.assertRaises(ValueError):
            assess(P,("p2","edit-master"),[["p2",ID,"policy","unknown"]])

    def test_decision_table(self):
        table = {
          ("enforce","allow"): [("unproven:policy","unproven:policy"),("unexpected_denial","conflict"),
                                  ("unproven:business","complete"),("unproven:enforcement","unproven:enforcement")],
          ("enforce","deny"): [("unproven:policy","unproven:policy"),("controlled_denial","conflict"),
                               ("unexpected_allow","unexpected_allow"),("unproven:enforcement","unproven:enforcement")],
          ("observe","allow"): [("unproven:policy","unproven:policy"),("observe_only","conflict"),
                                 ("observe_only","observe_only"),("observe_only","observe_only")],
          ("observe","deny"): [("unproven:policy","unproven:policy"),("observe_only","conflict"),
                                ("observe_only","observe_only"),("observe_only","observe_only")]
        }
        for mode,rule,i,b,foreign in product(("enforce","observe"),("allow","deny"),range(4),range(2),range(2)):
            events = [["x",ID,"business","completed"]] if b else []
            if i:
                events += [["x","old" if foreign else ID,"policy",("blocked","passed","would_block")[i-1]]]
            self.assertEqual(assess(dict(P,mode=mode,default=rule),("x","new"),events),
                             table[(mode,rule)][0 if foreign else i][b])

    def test_recovery(self):
        k=dict(D["requests"])
        p=dict(P,identity="paper-service-r3")
        e=D["recovery"]
        for rows in permutations(e):
            self.assertTrue(recovered(P,p,k,rows))
        for i in range(len(e)):
            self.assertFalse(recovered(P,p,k,e[:i]+e[i+1:]))
        self.assertFalse(recovered(P,P,k,e))
        self.assertFalse(recovered(P,dict(p,mode="observe"),k,e))
        self.assertFalse(recovered(P,dict(p,default="allow"),k,e))
        self.assertFalse(recovered(P,dict(p,rules={"emit-result":"allow"}),k,e))

if __name__=="__main__":
    unittest.main()
