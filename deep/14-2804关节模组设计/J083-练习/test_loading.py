import unittest
from fixtures import CSV
from loading import replay


class LoadingTest(unittest.TestCase):
    def test_hand_integrals_and_direction(self):
        out=replay(CSV)
        self.assertEqual((out['forward']['input_j'],out['forward']['mechanical_j']),(16,10))
        self.assertAlmostEqual(out['forward']['ratio'],5/8,12)
        self.assertAlmostEqual(out['reverse']['ratio'],5/11,12)
        self.assertAlmostEqual(out['recovers']['ratio'],3/5,12)
        self.assertEqual((out['recovers']['input_j'],out['recovers']['mechanical_j']),(-6,-10))

    def test_no_efficiency_for_baseline_or_transition(self):
        out=replay(CSV)
        for k in ('slow_baseline','switch'):
            self.assertIsNone(out[k]['ratio'])
        self.assertEqual(out['slow_baseline']['input_j'],8)
        self.assertTrue(all(not x['operation_approval'] for x in out.values()))

    def test_plateau_not_from_final_value(self):
        out=replay(CSV)
        self.assertEqual(out['forward']['thermal_label'],'paper_sampled_plateau')
        self.assertEqual(out['reverse']['thermal_label'],'paper_not_steady')
        self.assertEqual(out['switch']['thermal_label'],'paper_not_steady')
        self.assertEqual(out['recovers']['thermal_label'],'paper_sampled_plateau')

    def test_inconsistent_quadrant_or_power_refusal(self):
        with self.assertRaisesRegex(ValueError,'quadrant'):
            replay(CSV.replace('5,1,3,26','5,1,-3,26'))
        with self.assertRaisesRegex(ValueError,'balance'):
            replay(CSV.replace('5,1,3,26','2,1,3,26'))

    def test_missing_time_and_disconnected_temperature(self):
        for x in (CSV.replace('forward,motoring_pos,2,4','forward,motoring_pos,3,4'),
                  CSV.replace('3,1,2,26.1,26.15','3,1,2,25,26.15')):
            with self.assertRaisesRegex(ValueError,'discontinuous'):
                replay(x)

    def test_refuse_regeneration_as_motoring_ratio(self):
        y=CSV.replace('recovers,regen,0,2,-2','recovers,regen,0,2,-4')
        with self.assertRaisesRegex(ValueError,'accounting'):
            replay(y)
