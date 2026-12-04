import unittest
from lab import *
class Contract(unittest.TestCase):
    def test_hand_trace(self):
        r=audit(CONTRACT,EVENTS)
        self.assertEqual(r["counts"],{"pass":1,"fail":2,"unknown":1})
        self.assertEqual((r["rows"][0]["first_visible"],r["rows"][0]["useful_latency"]),(8,25))
    def test_cut_boundary(self):
        r=audit(dict(CONTRACT,stop=120),EVENTS)
        self.assertEqual(r["rows"][-1]["verdict"],"unknown")
        self.assertEqual(audit(dict(CONTRACT,stop=121),EVENTS)["rows"][-1]["verdict"],"fail")
    def test_usefulness_at_limit(self):
        ev=[(k,30 if k=="a" and s=="useful" else t,s) for k,t,s in EVENTS]
        self.assertEqual(audit(CONTRACT,ev)["rows"][0]["verdict"],"pass")
    def test_order_invariant(self):self.assertEqual(audit(CONTRACT,EVENTS),audit(CONTRACT,EVENTS[::-1]))
    def test_reject_foreign_clock(self):
        with self.assertRaises(ValueError):audit(dict(CONTRACT,clock="server"),EVENTS)
    def test_missing_offer(self):
        with self.assertRaises(ValueError):audit(CONTRACT,EVENTS[1:])
    def test_conflicting_terminals(self):
        with self.assertRaises(ValueError):audit(CONTRACT,EVENTS+[("a",46,"abandon")])
    def test_invalid_precedes_visible(self):
        with self.assertRaises(ValueError):
            audit(CONTRACT,[(k,1 if k=="a" and s=="useful" else t,s) for k,t,s in EVENTS])
if __name__=="__main__":unittest.main()
