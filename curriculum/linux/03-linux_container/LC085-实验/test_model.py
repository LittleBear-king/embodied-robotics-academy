from itertools import product
import unittest
from model import check,load,recovery

D=load()
P=D["policy"]
C,B=[D["receipts"][s] for s in ("current","baseline")]

class Tests(unittest.TestCase):
    def test_fixed(self):
        for receipt,want in (
            (C,"paper_pass"),(None,"unproven:missing_receipt"),(B,"deny:subject"),
            (dict(C,signer="other"),"deny:signer"),(dict(C,issuer="other"),"deny:issuer"),
            (dict(C,root="other"),"deny:root"),(dict(C,platform="other"),"deny:platform"),
            (dict(C,tick=10),"paper_pass"),(dict(C,tick=20),"deny:time"),
            (dict(C,verified=False),"deny:verification_failed")):
            self.assertEqual(check(P,"current",receipt),want)
        self.assertEqual(recovery(P,"current",B,"baseline",B),("deny:subject","paper_recovery"))
        self.assertEqual(recovery(P,"current",None,"baseline",None),
                         ("unproven:missing_receipt","recovery_unproven"))
        self.assertEqual(recovery(P,"current",None,"current",C),
                         ("unproven:missing_receipt","recovery_unproven"))
        for patch in ({"verified":1},{"tick":True}):
            with self.assertRaises(ValueError):
                check(P,"current",dict(C,**patch))

    def test_cube(self):
        for flags in product((False,True),repeat=8):
            approved, verified, subject, platform, signer, issuer, root, fresh=flags
            chosen="current" if approved else "extra-release"
            r=dict(C,verified=verified,subject=chosen if subject else "other",
                   platform=C["platform"] if platform else "other",
                   signer=C["signer"] if signer else "other",
                   issuer=C["issuer"] if issuer else "other",
                   root=C["root"] if root else "other",tick=15 if fresh else 20)
            self.assertEqual(check(P,chosen,r)=="paper_pass",all(flags))

if __name__=="__main__":
    unittest.main()
