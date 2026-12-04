from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from model import decide

FIX=json.loads(Path(__file__).with_name("cases.json").read_text())
GATES=("found","compatible","trusted","dependencies","init")


class CourseTest(unittest.TestCase):
    def test_happy_and_unchanged(self):
        d=deepcopy(FIX)
        self.assertEqual(decide(d),("ready-evidence","released",
            ["module-"+k for k in GATES]+["match","provider-ready","image-acquired",
              "identity","handoff","device_report","release"]))
        self.assertEqual(d,FIX)

    def test_built_in_is_not_external(self):
        d=deepcopy(FIX)
        d.update(mode="builtin",builtin=True,module={})
        self.assertEqual(decide(d)[0],"ready-evidence")
        self.assertEqual(decide(dict(d,builtin=False)),("no-builtin-evidence","none",[]))
        self.assertEqual(decide(dict(d,match=False)),("no-match","none",["builtin"]))

    def test_dependency_and_object_boundaries(self):
        for p in ("late","invalid"):
            d=dict(FIX,provider=p)
            self.assertEqual(decide(d)[0:2],("provider-"+p,"none"))
        self.assertEqual(decide(dict(FIX,request=None))[0:2],("image-missing","none"))
        self.assertEqual(decide(dict(FIX,request=["影","橙"]))[0:2],("identity","released"))

    def test_wrong_reply_identity(self):
        for event in ("handoff","device_report"):
            for index, wrong in enumerate(("乙",8,"其它","橙","maybe")):
                d=deepcopy(FIX)
                d[event][index]=wrong
                self.assertEqual(decide(d)[0],event+"-unproved")
            d=deepcopy(FIX)
            d[event][-1]="no"
            self.assertEqual(decide(d)[0],event+"-failed")

    def test_reference_checks(self):
        # Independent coordinate oracle: earliest false module bit and decision table.
        combos = 0
        table = {(f,g): ("handoff-failed" if f==0 else "handoff-unproved" if f==1
                         else "device_report-failed" if g==0 else "device_report-unproved" if g==1
                         else "ready-evidence") for f,g in product(range(3),repeat=2)}
        for code,img,f,g,borrow in product(range(32),range(3),range(3),range(3),range(3)):
            d=deepcopy(FIX)
            d["module"]=dict(zip(GATES,[c=="1" for c in f"{code:05b}"]))
            d.update(request=(None,["影","橙"],FIX["expected"])[img],borrows=borrow)
            for key,ix in (("handoff",f),("device_report",g)):
                d[key]=((*FIX[key][0:4],"no"),None,FIX[key])[ix]
                if type(d[key]) is tuple:
                    d[key]=list(d[key])
            judge,tail,rows=decide(d)
            candidates={i:"module-"+k for i,k in enumerate(GATES) if not d["module"][k]}
            candidates[5] = ("image-missing","identity",table[f,g])[img]
            first=min(candidates)
            self.assertEqual(judge,candidates[first])
            acquired=first==5 and img!=0
            self.assertEqual(tail,("wait" if borrow else "released") if acquired else "none")
            self.assertEqual(rows.count("release"),int(acquired and not borrow))
            self.assertEqual(rows.count("image-acquired"),int(acquired))
            combos+=1
        self.assertEqual(combos,2592)

    def test_shape_rejected(self):
        for changes in ({"mode":"other"},{"provider":"unknown"},{"device":None},
                        {"request":["影"]},{"expected":["影",0]},{"borrows":True},{"attempt":False}):
            with self.assertRaises(ValueError):
                decide(dict(FIX,**changes))


if __name__=="__main__":
    unittest.main()
