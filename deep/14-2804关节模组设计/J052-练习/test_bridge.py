from dataclasses import replace
from fractions import Fraction as F
from unittest import TestCase
from bridge import DEMO, RESISTANCE, Slice, conduction_loss, gate_claim


class BridgeTest(TestCase):
    def test_independent_path_budget_equals_device_ledger(self):
        expected = F(1, 20)*(F(1, 2)*4 + F(1, 4)*9 + F(1, 4))
        data = conduction_loss(DEMO, RESISTANCE)
        self.assertEqual(expected, F(9, 40))
        self.assertEqual(sum(data.values()), expected)
        self.assertEqual(data["WL"], F(27, 400))
        self.assertEqual(data["UH"], F(1, 25))

    def test_current_sign_does_not_change_toy_channel_loss(self):
        neg = tuple(replace(s, switches=tuple((k, -i) for k, i in s.switches)) for s in DEMO)
        self.assertEqual(conduction_loss(neg, RESISTANCE), conduction_loss(DEMO, RESISTANCE))

    def test_average_current_squared_not_equivalent_to_mean_square(self):
        r = RESISTANCE["WL"]
        self.assertEqual(conduction_loss(DEMO, RESISTANCE)["WL"], F(1, 4)*9*r)
        self.assertNotEqual(conduction_loss(DEMO, RESISTANCE)["WL"], (F(1, 4)*3)**2*r)

    def test_incomplete_and_same_leg_overlap_rejected(self):
        for rows in (DEMO[:-1], [Slice(F(1), (("UH", F(1)), ("UL", F(1))))]):
            with self.assertRaises(ValueError):
                conduction_loss(rows, RESISTANCE)

    def test_reset_and_request_are_not_independent_off_evidence(self):
        self.assertEqual(gate_claim(driver_supply_record=True, reset_held=True,
                                    independent_inhibit_seen=False, request_seen=False),
                         "default_off_unverified")
        self.assertEqual(gate_claim(driver_supply_record=False, reset_held=True,
                                    independent_inhibit_seen=True, request_seen=True),
                         "abstract_inhibit_evidence")

    def test_complete_request_does_not_grant_any_actuation(self):
        self.assertEqual(gate_claim(driver_supply_record=True, reset_held=False,
                                    independent_inhibit_seen=True, request_seen=True),
                         "request_not_an_actuation_claim")
