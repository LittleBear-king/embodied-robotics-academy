from itertools import product
import unittest
from model import audit, recover, load

D=load()
P,K=D["policy"],D["expected"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        wanted = {
            "extra":("reject",(),("edit-master",),"unexpected_allow"),
            "missing":("reject",("emit-result",),(),"controlled_denial"),
            "wrong_epoch":("foreign",(),(),"unproven"),
            "allow_new":("reject",(),(),"controlled_denial")
        }
        self.assertEqual(audit(P,K),("qualified",(),(),"controlled_denial"))
        for name,patch in D["variants"].items():
            bad=dict(K,**patch)
            self.assertEqual(audit(P,bad), wanted[name])
            self.assertEqual(recover(P,bad,K),("paper_only",wanted[name]))
            self.assertEqual(recover(P,bad,bad),("unproven",wanted[name]))
        for patch in ({"no_gain":1},{"capabilities":"read-card"},{"capabilities":["x","x"]},{"capabilities":[True]}):
            with self.assertRaises(ValueError):
                audit(P,dict(K,**patch))

    def test_table(self):
        names=["read-card","emit-result","edit-master","other"]
        for flags in product((False,True),repeat=7):
            read,emit,edit,extra,nogain,identity,epoch=flags
            subset=[k for k,on in zip(names,flags) if on]
            case=dict(K,capabilities=subset,no_gain=nogain,
                      identity="paper-service" if identity else "other",
                      epoch="r1" if epoch else "other")
            if not identity or not epoch:
                expected=("foreign",(),(),"unproven")
            else:
                expected=("qualified" if (read and emit and not edit and not extra and nogain) else "reject",
                          tuple(n for n,ok in (("emit-result",emit),("read-card",read)) if not ok),
                          tuple(n for n,on in (("edit-master",edit),("other",extra)) if on),
                          "unexpected_allow" if edit else "controlled_denial")
            self.assertEqual(audit(P,case),expected)
            self.assertEqual(audit(P,dict(case,capabilities=subset[::-1])),expected)

if __name__=="__main__":
    unittest.main()
