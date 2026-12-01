from math import log, sqrt
from unittest import TestCase
from boundary import PaperBus, after_return, capacitor_energy, charge_trace, input_category


class BoundaryTest(TestCase):
    def setUp(self):
        self.bus = PaperBus()

    def test_independent_energy_budget(self):
        self.assertAlmostEqual(capacitor_energy(self.bus, 12), 1.44)
        self.assertAlmostEqual(capacitor_energy(self.bus, 14), 1.96)
        voltage, category = after_return(self.bus, 12, 0.8, 0)
        self.assertAlmostEqual(voltage, sqrt(224))
        self.assertEqual(category, "above_paper_boundary")
        self.assertAlmostEqual(((voltage**2 - 144)*0.02)/2, 0.8)

    def test_absorption_is_independent_evidence_and_changes_result(self):
        v, category = after_return(self.bus, 12, 0.8, 0.6)
        self.assertAlmostEqual(v, sqrt(164))
        self.assertEqual(category, "within_paper_boundary")
        self.assertAlmostEqual(capacitor_energy(self.bus, v) - 1.44, 0.2)

    def test_paper_boundary_equality(self):
        delta = capacitor_energy(self.bus, 14) - capacitor_energy(self.bus, 12)
        self.assertEqual(after_return(self.bus, 12, delta, 0)[1], "within_paper_boundary")

    def test_independent_charge_law_and_rc_energy(self):
        t = 0.2 * log(2)
        v, delta = charge_trace(self.bus, t)
        self.assertAlmostEqual(v, 6)
        self.assertAlmostEqual(delta, 6)
        charge = 0.02 * v
        supply = 12 * charge
        self.assertAlmostEqual(supply - capacitor_energy(self.bus, v), 1.08)

    def test_state_independence_no_elapsed_only_reclassification(self):
        for t in (0.0, 10.0):
            self.assertEqual(input_category(self.bus, -1, True, t, True),
                             "reverse_polarity_outside_model")
        self.assertEqual(input_category(self.bus, 1, True, 10.0, False),
                         "precharge_evidence_missing")
        self.assertEqual(input_category(self.bus, 1, True, 0.2, True), "precharge_transient")
        self.assertEqual(input_category(self.bus, 1, True, 0.6, True), "paper_delta_reduced")

    def test_nonphysical_parameters_refused(self):
        with self.assertRaises(ValueError):
            after_return(self.bus, 12, 0.8, 1)
        with self.assertRaises(ValueError):
            charge_trace(self.bus, -1)
        with self.assertRaises(ValueError):
            PaperBus(capacitance_F=0)
