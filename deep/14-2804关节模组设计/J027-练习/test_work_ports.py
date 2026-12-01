import unittest
from fractions import Fraction as Q
from work_ports import audit, FWD, REV


class TestPorts(unittest.TestCase):
    def test_forward_and_reverse_different(self):
        f, r = audit(FWD), audit(REV)
        self.assertEqual((f["status"],f["efficiency"],f["loss"]),("forward",Q(".8"),Q(".096")))
        self.assertEqual((r["status"],r["efficiency"],r["loss"]),("reverse",Q(".4"),Q(".048")))

    def test_datum_offsets(self):
        ma,mb,oa,ob,mt,ot = map(Q, REV[0])
        shifted = ((ma+3,mb+3,oa-5,ob-5,mt,ot),)
        self.assertEqual(audit(REV),audit(shifted))

    def test_coordinate_flip_changes_conjugate_torque(self):
        ma,mb,oa,ob,mt,ot = map(Q,REV[0])
        self.assertEqual(audit(REV),audit(((-ma,-mb,oa,ob,-mt,ot),)))
        self.assertEqual(audit(((-ma,-mb,oa,ob,mt,ot),))["status"],"no_valid_transfer_interval")

    def test_discontinuity_empty_and_subdivision(self):
        self.assertEqual(audit(())["status"], "empty_interval")
        self.assertEqual(audit(FWD + FWD)["status"], "incomplete_or_discontinuous")
        rows = ((0,".2",0,".05","1.2","-3.84"),(".2",".4",".05",".1","1.2","-3.84"))
        self.assertEqual(audit(rows), audit(FWD))

    def test_storage_change_vs_negative_passive_residual(self):
        rows = ((0,"-.4",0,"-.1",".3","-.8"),)
        self.assertEqual(audit(rows)["status"], "negative_passive_residual")
        self.assertEqual(audit(rows,"-.05")["status"], "storage_change_not_steady")
        self.assertEqual(audit(rows,"-.05",stored_tol=".05")["status"], "port_ratio_above_one")
        self.assertEqual(audit(REV,None)["status"], "storage_unknown")

    def test_static_not_transferring_and_tiny_input_guard(self):
        self.assertEqual(audit(((0,0,0,0,0,"-.5"),))["status"],"no_two_port_motion")
        self.assertEqual(audit(REV,energy_floor=".1")["status"],"no_valid_transfer_interval")
        with self.assertRaises(ValueError):
            audit(REV,energy_floor=0)
