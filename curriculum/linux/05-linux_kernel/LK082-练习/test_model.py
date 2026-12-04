from copy import deepcopy
from itertools import combinations_with_replacement,product
import json
from pathlib import Path
import unittest
from model import audit

D=json.loads(Path(__file__).with_name("cases.json").read_text())


class PaperPair(unittest.TestCase):
    def test_default_and_unchanged(self):
        d=deepcopy(D)
        self.assertEqual(audit(**d),("paired",(7,11),"reject","restored"))
        self.assertEqual(d,D)

    def test_scope_coverage_and_restore(self):
        d=deepcopy(D);d["requested"]["enabled"].pop()
        self.assertEqual(audit(**d)[0],"scope")
        d=deepcopy(D);d["actual"]["environment"][0]="旧"
        self.assertEqual(audit(**d)[0],"intervention-unproved")
        d=deepcopy(D);d["actual"]["enabled"].append("额外点")
        self.assertEqual(audit(**d)[0],"intervention-diverged")
        d=deepcopy(D);d["capture"]["complete"]=False;d["restored"]["enabled"]=[]
        self.assertEqual(audit(**d),("coverage",None,None,"different"))
        d=deepcopy(D);d["capture"]["window"][1]=41;d["restored"]["environment"][0]="旧"
        self.assertEqual(audit(**d),("coverage",None,None,"unverified"))

    def test_wrong_owner_cannot_fill(self):
        for i,value in enumerate((3,"乙",6,"白")):
            d=deepcopy(D);d["capture"]["events"][-1][2][i]=value
            self.assertEqual(audit(**d)[0],"missing")
        d=deepcopy(D);d["capture"]["events"].pop()
        self.assertEqual(audit(**d)[0],"missing")

    def test_duplicate_and_different_clock(self):
        d=deepcopy(D);d["capture"]["events"].append(d["capture"]["events"][0])
        self.assertEqual(audit(**d)[0],"ambiguous")
        d=deepcopy(D);d["capture"]["events"][-1][1]="钟乙"
        self.assertEqual(audit(**d)[0],"clock")

    def test_independent_discrete_interval_differences(self):
        spans=list(combinations_with_replacement(range(8),2))
        checks=0
        for (a,b),(c,d),result in product(spans,spans,("ok","reject")):
            s=deepcopy(D);s["capture"]["events"]=[["接纳点","钟甲",s["key"],a,b,None],
                                                ["答复点","钟甲",s["key"],c,d,result]]
            possible={y-x for x in range(a,b+1) for y in range(c,d+1)}
            tag,band,reported,tail=audit(**s)
            if not any(z>=0 for z in possible):
                self.assertEqual((tag,band,reported),("reverse",None,None))
            elif any(z<0 for z in possible):
                self.assertEqual((tag,band,reported),("overlap",None,None))
            else:
                self.assertEqual((tag,band,reported),("paired",(min(possible),max(possible)),result))
            self.assertEqual(tail,"restored")
            checks+=1
        self.assertEqual(checks,2592)

    def test_malformed(self):
        for col,value in ((3,True),(4,40),(5,"other"),(0,"运行点")):
            d=deepcopy(D);d["capture"]["events"][-1][col]=value
            with self.assertRaises(ValueError):
                audit(**d)


if __name__=="__main__":
    unittest.main()
