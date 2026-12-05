from itertools import product
from pathlib import Path
import json
import unittest

from model import evaluate

DATA=json.loads(Path(__file__).with_name("cases.json").read_text())


def oracle(events,cap,age):
    removals={}
    use=None
    peak=0
    table=[]
    for i,row in enumerate(events):
        t=row[1]
        ids={j for j,previous in enumerate(events[:i])
             if previous[0]=="in" and j not in removals}
        if row[0]=="in":
            evicted=min(ids) if len(ids)==cap else None
            if evicted is not None:
                removals[evicted]="capacity"
                ids.remove(evicted)
            ids.add(i)
            item=(row[2],None if evicted is None else events[evicted][2],len(ids))
        elif ids:
            k=min(ids)
            _,a,key,s,v=events[k]
            kind="expired" if s+age<t else "used"
            removals[k]=kind
            ids.remove(k)
            item=(kind,key,t-s,t-a,len(ids))
            if kind=="used":
                use=dict(id=key,source=s,t=t,value=v)
        else:
            item=("empty",None,None,None,0)
        peak=max(peak,len(ids))
        table.append(item)
    pending=[row[2] for i,row in enumerate(events) if row[0]=="in" and i not in removals]
    return table,use,pending,peak


class Paper(unittest.TestCase):
    def test_hand_examples(self):
        a,b,c,d,e=map(evaluate,DATA)
        self.assertEqual(a["counts"],dict(arrivals=3,capacity=1,expired=1,used=1,empty=0))
        self.assertEqual(a["visible"][0]["id"],"B")
        self.assertEqual(a["visible"][1]["age"],3)
        self.assertEqual(a["counts"],b["counts"])
        self.assertEqual(a["last"],b["last"])
        self.assertEqual(b["truncated"],4)
        self.assertEqual(c["pending"],["C"])
        self.assertEqual(c["counts"]["expired"],2)
        self.assertEqual(d["last"]["value"],0)
        self.assertEqual(d["counts"]["empty"],1)
        self.assertEqual(d["visible"],[])
        self.assertEqual(e["last"]["id"],"earlier-source")

    def test_prefix_survivors(self):
        n=0
        for seq,capacity,gate in product(product(range(3),repeat=5),(1,2,3),(0,1,3)):
            events=[]
            for i,k in enumerate(seq):
                t=i//2
                events.append(["take",t] if k==0 else ["in",t,str(i),t-(k-1),i])
            result=evaluate(dict(capacity=capacity,age=gate,tail=5,events=events))
            table,last,pending,peak=oracle(events,capacity,gate)
            seen=[]
            for x in result["visible"]:
                if x["event"]=="in":
                    seen.append((x["id"],x["evicted"],x["depth"]))
                else:
                    seen.append((x["kind"],x["id"],x.get("age"),x.get("wait"),x["depth"]))
            self.assertEqual(seen,table)
            self.assertEqual((result["last"],result["pending"],result["peak"]),(last,pending,peak))
            c=result["counts"]
            self.assertEqual(c["arrivals"],c["capacity"]+c["expired"]+c["used"]+len(pending))
            n+=1
        self.assertEqual(n,2187)

    def test_age_gate_and_invalid(self):
        base=DATA[0]
        a=evaluate(base)
        b=evaluate(dict(base,age=7))
        self.assertEqual(a["pending"],b["pending"])
        self.assertEqual(a["counts"]["capacity"],b["counts"]["capacity"])
        self.assertEqual([x["id"] for x in a["visible"]],[x["id"] for x in b["visible"]])
        self.assertNotEqual(a["counts"]["expired"],b["counts"]["expired"])
        with self.assertRaises(ValueError):
            evaluate(dict(base,events=[["in",1,"bad",2,0]]))
        with self.assertRaises(ValueError):
            evaluate(dict(base,events=[["take",2],["take",1]]))
