import json
from itertools import product
import unittest
from model import project,load,recovery

D=load()
P,R=D["policy"],D["records"]
B=R["ordinary"]
EXPECTED={"event":"finish","result":"ok","bucket":2}

class Tests(unittest.TestCase):
    def test_fixed(self):
        for key, label in (("ordinary","projected"),("unknown","deny:unknown_field"),
                           ("invalid_value","deny:enum"),("new_schema","deny:schema")):
            self.assertEqual(project(P,R[key]), (label, EXPECTED if key=="ordinary" else None))
        self.assertEqual(project(P,None),("deny:shape",None))
        self.assertEqual(project(P,{"private":"PAPER-RAW"}),("deny:missing",None))
        self.assertEqual(project(P,dict(B,bucket=True)),("deny:bucket",None))
        self.assertEqual(recovery(P,R["unknown"],B),(("deny:unknown_field",None),"paper_recovery"))
        self.assertEqual(recovery(P,R["unknown"],R["invalid_value"]),(("deny:unknown_field",None),"unproven"))

    def test_projection(self):
        for good_schema,good_event,good_result,bucket,unknown,private,detail in product(
            (False,True),(False,True),(False,True),(-1,0,1,2,3,4,True),
            (False,True),(False,True),(False,True)
        ):
            row=dict(schema="paper-r1" if good_schema else "paper-r2",
                     event="finish" if good_event else "PAPER-EVENT",
                     result="ok" if good_result else "PAPER-RESULT",bucket=bucket)
            if unknown: row["other"]="PAPER-UNKNOWN"
            if private: row["private"]="PAPER-PRIVATE"
            if detail: row["detail"]=["PAPER-NESTED",{"name":"PAPER-HIDDEN"}]
            okay=good_schema and good_event and good_result and type(bucket) is int and 0<=bucket<=3 and not unknown
            result, out = project(P,row)
            self.assertEqual(result=="projected",okay)
            self.assertEqual(out,dict(EXPECTED,bucket=bucket) if okay else None)
            self.assertNotIn("PAPER-",json.dumps((result,out)))
            self.assertEqual(project(P,dict(reversed(list(row.items())))),(result,out))

if __name__=="__main__":
    unittest.main()
