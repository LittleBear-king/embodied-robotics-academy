from itertools import product
import unittest
from vector_view import Card, audit

def c(role,name,tick,run="workbook"):
    return Card(role,name,tick,run)

class Routing(unittest.TestCase):
    def test_all_label_combinations(self):
        for e,t,h in product(("a","b"),repeat=3):
            records=(c("entry","entry-"+e,1),c("table","table-"+t,2),
                     c("receipt","handler-"+h,3))
            self.assertEqual(audit("b",records),(e=="b",t=="b",t==h))
            self.assertEqual(audit("a",reversed(records)),(e=="a",t=="a",t==h))

    def test_absent_or_wrong_round(self):
        self.assertEqual(audit("b",(c("entry","entry-b",1),
             c("table","table-b",2,"old"),c("receipt","handler-b",3))),
                         (True,None,None))
        self.assertEqual(audit("b",(c("table","table-a",1),)),
                         (None,False,None))

    def test_timestamp_strict(self):
        table=c("table","table-a",2)
        for i in (1,2):
            self.assertEqual(audit("a",(table,c("receipt","handler-a",i))),
                             (None,True,None))
        self.assertEqual(audit("a",(table,c("receipt","handler-b",3))),
                         (None,True,False))

    def test_invalid(self):
        for rows in ((c("entry","handler-a",1),),
                     (c("table","table-a",True),),
                     (c("entry","entry-a",1),c("entry","entry-b",2))):
            with self.assertRaises(ValueError):
                audit("a",rows)
        with self.assertRaises(ValueError):
            audit("other",())
