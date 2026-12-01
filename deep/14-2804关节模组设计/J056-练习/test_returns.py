from dataclasses import replace
from fractions import Fraction as F
from unittest import TestCase
from returns import balances, cases, added_signal_drop_mV

NODES = ("B+", "B-", "P", "M", "S")


class ReturnTests(TestCase):
    def test_named_loop_balance_in_each_model(self):
        for shared in (True, False):
            self.assertEqual(set(balances(cases(shared), NODES).values()), {F(0)})

    def test_missing_return_detects_imbalance(self):
        e = tuple(x for x in cases() if x.name != "return-shared")
        self.assertEqual(balances(e, NODES)["M"], F(9, 2))
        self.assertEqual(balances(e, NODES)["B-"], F(-9, 2))

    def test_voltage_reference_independent_units(self):
        # 3 A * 5 milliohm = 15 mV; 30 nH * 1 A/us = 30 mV.
        self.assertEqual(added_signal_drop_mV(True, F(1), F(4), F(3), F(5), F(30)), 45)
        self.assertEqual(added_signal_drop_mV(False, F(1), F(4), F(3), F(5), F(30)), 0)

    def test_polarity_and_rate(self):
        self.assertEqual(added_signal_drop_mV(True, F(4), F(1), F(3), F(5), F(30)), -45)
        self.assertEqual(added_signal_drop_mV(True, F(1), F(4), F(6), F(5), F(30)), 30)

    def test_scope_is_not_valid_for_noncause_duration(self):
        with self.assertRaises(ValueError):
            added_signal_drop_mV(True, F(1), F(4), F(0), F(5), F(30))

    def test_ambiguous_edge_rejected(self):
        with self.assertRaises(ValueError):
            balances(cases() + (replace(cases()[0], current_A=F(2)),), NODES)
