import unittest
from layout import audit, load_layout


class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.layout = load_layout()

    def test_clean_layout_and_adjacency(self):
        intervals, problems = audit(self.layout)
        self.assertEqual(problems, ())
        self.assertEqual(intervals['kernel-output'], (0x200000, 0x20a000))
        self.assertEqual(intervals['dtb'], (0x20a000, 0x20a800))
        self.assertEqual(intervals['initrd'], (0x210000, 0x216000))

    def test_output_not_compressed_size_controls_overlap(self):
        self.layout['kernel']['output']['bytes'] += 1
        self.assertIn('kernel-output intersects dtb', audit(self.layout)[1])

    def test_initrd_end_is_exclusive_and_must_match(self):
        self.layout['initrd']['end'] = '0x215fff'
        self.assertIn('initrd endpoints disagree with length', audit(self.layout)[1])

    def test_dtb_extent_includes_full_claimed_blob(self):
        self.layout['dtb']['total_bytes'] = self.layout['dtb']['buffer_bytes'] + 1
        self.assertIn('dtb declared size exceeds buffer', audit(self.layout)[1])

    def test_explicit_reservation_and_bank(self):
        self.layout['scratch']['start'] = '0x217000'
        self.layout['scratch']['bytes'] = 0xa000
        _, problems = audit(self.layout)
        self.assertIn('scratch outside usable window', problems)
        self.assertIn('scratch intersects reservation firmware', problems)

    def test_scratch_can_overwrite_input_in_conservative_model(self):
        self.layout['scratch']['start'] = '0x218000'
        self.assertIn('kernel-input intersects scratch', audit(self.layout)[1])

    def test_invalid_endpoint_is_not_wrapped(self):
        self.layout['scratch']['start'] = '0xffffff'
        with self.assertRaises(ValueError):
            audit(self.layout)
