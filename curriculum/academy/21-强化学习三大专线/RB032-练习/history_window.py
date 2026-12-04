from dataclasses import dataclass,replace
from itertools import product,permutations
import sys
import unittest

@dataclass(frozen=True)
class Row:
    sample:int
    arrival:int
    value:int | None
    epoch:int=2
    version:str="history-paper-v1"
    axis:str="paper-axis"
    unit:str="mrad"
    source:str="paper-observation"

def window(rows,now=10,start=7):
    if type(now) is not int or type(start) is not int or not 0<=start<=now:
        return "INVALID_CUTOFF",()
    # Batch-only structural check; observation membership still requires arrival.
    if any(type(r.arrival) is not int for r in rows):
        return "INVALID_BATCH",()
    out=[]
    for tick in range(now-3,now+1):
        if tick<start:
            out.append((tick,"BEFORE_EPOCH",None,False))
            continue
        admitted=[r for r in rows if type(r.sample) is int and r.sample==tick
                  and r.arrival<=now and type(r.epoch) is int and r.epoch==2]
        if not admitted:
            tag,value="MISSING",None
        elif len(admitted)!=1:
            tag,value="AMBIGUOUS",None
        else:
            r=admitted[0]
            if (r.version!="history-paper-v1" or r.axis!="paper-axis"
                    or r.unit!="mrad" or r.source!="paper-observation"
                    or r.arrival<r.sample
                    or r.value is not None and type(r.value) is not int):
                tag,value="CONTRACT",None
            elif r.value is None:
                tag,value="UNKNOWN",None
            else:
                tag,value="OK",r.value
        out.append((tick,tag,value,tag=="OK"))
    return ("COMPLETE" if all(o[-1] for o in out) else "PARTIAL"),tuple(out)

UP=(Row(7,7,-3),Row(8,8,-2),Row(9,9,-1),Row(10,10,0))
DOWN=(Row(7,7,3),Row(8,8,2),Row(9,9,1),Row(10,10,0))

class Checks(unittest.TestCase):
    def test_order_and_aliasing(self):
        self.assertEqual(window(UP)[1][-1],window(DOWN)[1][-1])
        self.assertEqual([x[2] for x in window(UP)[1]],[-3,-2,-1,0])
        self.assertEqual([x[2] for x in window(DOWN)[1]],[3,2,1,0])
        for seq in permutations(UP):
            self.assertEqual(window(seq),window(UP))

    def test_holes(self):
        missing=(UP[0],UP[2],UP[3])
        self.assertEqual(window(missing)[1][1],(8,"MISSING",None,False))
        self.assertEqual(window(UP[:1]+(replace(UP[1],value=None),)+UP[2:])[1][1],
                         (8,"UNKNOWN",None,False))
        self.assertEqual(window(UP)[1][-1],(10,"OK",0,True))

    def test_reset_and_boundaries(self):
        self.assertEqual(window(UP,10,9)[1][:2],((7,"BEFORE_EPOCH",None,False),
                                                 (8,"BEFORE_EPOCH",None,False)))
        self.assertEqual(window(UP[:1]+(replace(UP[1],epoch=1),)+UP[2:])[1][1],
                         (8,"MISSING",None,False))
        self.assertEqual(window((),0,0)[1][0],(-3,"BEFORE_EPOCH",None,False))

    def test_pending_and_overlap(self):
        late=replace(UP[2],arrival=11)
        rows=UP[:2]+(late,)+UP[3:]
        self.assertEqual(window(rows,10)[1][2],(9,"MISSING",None,False))
        self.assertEqual(window(rows,11)[1][1],(9,"OK",-1,True))
        self.assertEqual(window(UP+(replace(UP[1],arrival=11),),10),window(UP,10))
        self.assertEqual(window(UP+(replace(UP[1],arrival=11),),11)[1][0],
                         (8,"AMBIGUOUS",None,False))

    def test_bad_contract(self):
        for kw in (dict(unit="rad"),dict(axis="other"),dict(version="old"),
                   dict(source="echo"),dict(value=True),dict(arrival=6)):
            self.assertEqual(window((replace(UP[0],**kw),)+UP[1:])[1][0][1],"CONTRACT")
        self.assertEqual(window((replace(UP[0],arrival=True),))[0],"INVALID_BATCH")

    def test_grid(self):
        for states in product("MOUL",repeat=4):
            rows=[]
            oracle=[]
            for i,s in enumerate(states,7):
                if s=="O":
                    rows.append(Row(i,i,i-7))
                    oracle.append((i,"OK",i-7,True))
                elif s=="U":
                    rows.append(Row(i,i,None))
                    oracle.append((i,"UNKNOWN",None,False))
                else:
                    if s=="L":
                        rows.append(Row(i,11,i-7))
                    oracle.append((i,"MISSING",None,False))
            self.assertEqual(window(rows),("COMPLETE" if states==("O",)*4 else "PARTIAL",
                                           tuple(oracle)))

def report():
    print("history-paper-v1; mrad; grid ms; paper-axis; epoch=2; physical=UNVERIFIED")
    for name,rows,now,start in (
        ("up",UP,10,7),("down",DOWN,10,7),("gap",(UP[0],UP[2],UP[3]),10,7),
        ("reset",UP,10,9),("late-before",UP[:2]+(replace(UP[2],arrival=11),)+UP[3:],10,7),
        ("late-after",UP[:2]+(replace(UP[2],arrival=11),)+UP[3:],11,7),
    ):
        print(name,*window(rows,now,start))
    print("grid=256; slots oldest-to-newest; no model inference or actuation")

if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        report()
    else:
        unittest.main()
