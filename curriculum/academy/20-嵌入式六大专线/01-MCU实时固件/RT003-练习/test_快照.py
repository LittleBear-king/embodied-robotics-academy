import unittest
from 快照模拟器 import Bus,read_pair,validated,exhaustive
class Audit(unittest.TestCase):
    def test_both_orders_are_unsafe(self):
        for order,expected in [('HL',0),('LH',7)]:
            bus=Bus(3,(0,1)); self.assertEqual(read_pair(bus,order),expected)
            self.assertNotIn(expected,[e[1] for e in bus.trace])
    def test_reject_then_accept(self):
        bus=Bus(3,(0,1,0,0,1,0))
        self.assertEqual(validated(bus,2),5)
    def test_budget_exhaustion(self):
        bus=Bus(3,(0,1,0,3,1,0))
        self.assertIsNone(validated(bus,2))
        self.assertEqual(bus.i,6)
    def test_latch(self):
        bus=Bus(3,(0,1));self.assertEqual(read_pair(bus,'latch'),3)
        with self.assertRaises(ValueError): Bus(0,(0,)).read('hold')
    def test_latch_overwrite(self):
        bus=Bus(3,(0,1,0));lo=bus.read('latch')
        bus.read('latch')  # 假想另一消费者重写共享锁存
        self.assertEqual((bus.read('hold')<<2)|lo,7)
    def test_aba_before_full_turn(self):
        bus=Bus(3,(0,1,12))
        self.assertEqual(validated(bus,1),0)
        self.assertEqual(bus.trace[1][1],4)
        self.assertLess(sum(bus.gaps),16)
    def test_exact_bound_and_no_existing_state(self):
        bus=Bus(3,(0,1,11))
        self.assertIsNone(validated(bus,1))
        bus=Bus(2,(0,3,11))
        self.assertEqual(validated(bus,1),1)
        self.assertNotIn(1,[i%16 for i in range(2,17)])
    def test_exhaustive(self):
        n,r=exhaustive()
        self.assertEqual((n,r),(80,320))
if __name__=='__main__': unittest.main()
