import copy
from itertools import permutations, product
import json
from pathlib import Path
import unittest
from model import record

FIX = json.loads(Path(__file__).with_name("cases.json").read_text())
MAP = FIX["map"]
S = ["start","甲",2,"dma","舟","入",9,3,"青"]
F = ["finish","甲",2,"青"]
U = ["unmap","甲",2,"舟",12,"入"]


class TestPaperLedger(unittest.TestCase):
    def test_manual_case(self):
        before = copy.deepcopy(FIX)
        state, ledger = record(MAP, FIX["events"])
        self.assertEqual(state, "revoked")
        self.assertEqual([x[1] for x in ledger],
                         ["domain","range","start","busy","job","finish","mapping","unmap"])
        self.assertEqual(FIX, before)

    def test_absent_is_not_ready(self):
        self.assertEqual(record(dict(MAP, ok=False), [S,F,U]),
                         ("absent",[("absent","absent","absent")]*3))
        self.assertEqual(record(MAP, [U,U]),
                         ("revoked",[("ready","unmap","revoked"),("revoked","revoked","revoked")]))

    def test_independent_byte_set(self):
        tests = 0
        for size,direction,off,n in product(range(1,8),("入","出"),range(-2,10),range(-2,10)):
            e = S[:5]+[direction,off,n,"青"]
            state,_ = record(dict(MAP, size=size,direction=direction), [e])
            addressed = set(range(off,off+n))
            expect = bool(addressed) and addressed <= set(range(size))
            self.assertEqual(state == "active", expect, (size,off,n))
            tests += 1
        self.assertEqual(tests,2016)

    def test_independent_chronology_coordinates(self):
        # Position oracle for unique S/U/F; wrong generation makes F inert.
        for seq,evidence in product(permutations("sfu"),(False,True)):
            pos = {x:i for i,x in enumerate(seq)}
            earlier_revoke = pos["u"] < pos["s"]
            ended_before_unmap = evidence and pos["s"] < pos["f"] < pos["u"]
            should_release = earlier_revoke or ended_before_unmap
            good_f = evidence and not earlier_revoke and pos["s"] < pos["f"]
            expected = "revoked" if should_release else ("done" if good_f else "active")
            rows = {"s":S,"f":F if evidence else ["finish","甲",1,"青"],"u":U}
            state,ledger = record(MAP,[rows[x] for x in seq])
            self.assertEqual(state, expected)
            self.assertEqual(ledger[pos["u"]][1] == "unmap",should_release)

    def test_same_text_wrong_context(self):
        for field,value in ((1,"乙"),(2,1),(4,"其他"),(5,"出"),(8,"")):
            e = S.copy(); e[field] = value
            self.assertEqual(record(MAP,[e])[0],"ready")
        for field,value in ((1,"乙"),(2,1),(3,"其他"),(4,3),(5,"出")):
            e = U.copy(); e[field] = value
            self.assertEqual(record(MAP,[S,F,e])[0],"done")
        for field,value in ((1,"乙"),(2,1),(3,"其他")):
            e = F.copy(); e[field] = value
            self.assertEqual(record(MAP,[S,e,U])[0],"active")

    def test_invalid_schema(self):
        for card,events in ((dict(MAP,size=True),[S]),(dict(MAP,ok=1),[S]),
                            (dict(MAP,extra=1),[S]),(MAP,[["unmap","甲"]]),
                            (MAP,[S[:7]+[True,"青"]]),(MAP,[["other"]])):
            with self.assertRaises(ValueError):
                record(card,events)


if __name__ == "__main__":
    unittest.main()
