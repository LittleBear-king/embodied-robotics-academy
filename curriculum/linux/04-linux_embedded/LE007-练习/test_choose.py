import unittest

from choose import evaluate


class ChooseTest(unittest.TestCase):
    def test_roles(self):
        target, build = evaluate()
        self.assertEqual((target['chosen'], target['width']), ('target', 4))
        self.assertEqual((build['chosen'], build['width']), ('build', 8))

    def test_build_metadata_poisoning(self):
        target, _ = evaluate(target_order=('build', 'target'))
        self.assertEqual(target['chosen'], 'build')
        self.assertEqual(target['issues'], ('package role mismatch', 'header width mismatch'))

    def test_absent_database_does_not_fall_back(self):
        target, _ = evaluate(target_order=())
        self.assertEqual(target['issues'], ('package not found',))

    def test_unknown_database_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(target_order=('unapproved',))
