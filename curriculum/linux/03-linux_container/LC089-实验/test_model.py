import unittest
from itertools import product
from model import evaluate,load

D=load()
S,C,Q=[D[k] for k in ("state","candidates","checks")]
G=C["compatible"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(evaluate("old",S,C["old"],Q),"deny:read")
        self.assertEqual(evaluate("read_only",S,C["read_only"],Q),"deny:write")
        self.assertEqual(evaluate("compatible",S,G,Q),"paper_recovery")
        for f,v,w in (("candidate","old","unproven:identity"),("generation","g6","unproven:identity"),
                      ("watermark",7,"deny:watermark"),("watermark",9,"deny:watermark"),
                      ("read",False,"unproven:behavior"),("write",False,"unproven:behavior"),
                      ("business",False,"unproven:behavior")):
            self.assertEqual(evaluate("compatible",S,G,dict(Q,**{f:v})),w)
        self.assertEqual(evaluate("compatible",S,G,None),"unproven:missing")
        for f,v in (("read",1),("watermark",True)):
            with self.assertRaises(ValueError):
                evaluate("compatible",S,G,dict(Q,**{f:v}))
    def test_gates(self):
        for flags in product((False,True),repeat=11):
            approval,platform,read,write,protocol,config,identity,watermark,pread,pwrite,business=flags
            c=dict(G,approved=approval,platform=S["platform"] if platform else "other",
                   read=G["read"] if read else [],write=G["write"] if write else [],
                   protocol=G["protocol"] if protocol else [],config=G["config"] if config else [])
            p=dict(Q,generation=Q["generation"] if identity else "old",
                   watermark=Q["watermark"] if watermark else 7,read=pread,write=pwrite,business=business)
            self.assertEqual(evaluate("compatible",S,c,p)=="paper_recovery",all(flags))

if __name__=="__main__":
    unittest.main()
