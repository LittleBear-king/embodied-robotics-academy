from itertools import product
import unittest
from model import analyze,report,LAYERS

class ReceiptTests(unittest.TestCase):
    def test_base(self):
        r=report()["base"]
        self.assertEqual(list(r["length"].values()),["pass"]*3)
        self.assertEqual(r["common"],[0,1,2])
        self.assertEqual((r["content"],r["business"]),("unknown","unknown"))
    def test_mutants(self):
        d=report()
        self.assertEqual(d["overlap"]["length"]["usb"],"fail")
        self.assertEqual(d["overlap_unknown"]["length"]["usb"],"unknown")
        self.assertEqual(d["conflict"]["content"],"fail")
        self.assertEqual(d["all_values"]["content"],"pass")
        self.assertEqual(d["wrong_era"],{"status":"reject"})
        self.assertEqual(d["usb_submit"]["length"]["usb"],"unknown")
    def test_cell_oracle(self):
        states=("absent","count","same","different")
        for choices in product(states,repeat=6):
            options=[choices[i:i+2] for i in (0,2,4)]
            layers={k:[] for k in LAYERS}
            for k,s in zip(LAYERS,options):
                for j,mode in enumerate(s):
                    if mode!="absent":
                        visible=[] if mode=="count" else [mode]
                        layers[k].append((j,j+1,visible,"ok","A"))
            d=analyze(layers,dict.fromkeys(LAYERS,True),"A",2)
            cols=list(zip(*options))
            known=[all(x in ("same","different") for x in col) for col in cols]
            conflict=any("same" in col and "different" in col for col in cols)
            self.assertEqual(d["common"],[i for i,x in enumerate(known) if x])
            self.assertEqual(d["content"],"fail" if conflict else "pass" if all(known) else "unknown")
            self.assertEqual(d["length"],{k:"pass" if "absent" not in s else "fail"
                                         for k,s in zip(LAYERS,options)})
    def test_declared_failure(self):
        layers={x:[(0,1,[1],"ok","A")] for x in LAYERS}
        layers["usb"].append((0,1,[1],"error","A"))
        r=analyze(layers,dict.fromkeys(LAYERS,False),"A",1)
        self.assertEqual(r["length"]["usb"],"fail")
    def test_conflicting_internal_dupe(self):
        rows={x:[(0,1,[1],"ok","A")] for x in LAYERS}
        rows["app"].append((0,1,[2],"ok","A"))
        self.assertEqual(analyze(rows,dict.fromkeys(LAYERS,True),"A",1)["content"],"fail")
    def test_over_capture(self):
        rows={x:[] for x in LAYERS}
        rows["usb"]=[(0,1,[1,2],"ok","A")]
        self.assertEqual(analyze(rows,dict.fromkeys(LAYERS,True),"A",1),{"status":"reject"})
