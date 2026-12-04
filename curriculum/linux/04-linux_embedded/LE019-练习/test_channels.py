import copy
import unittest

from channels import classify, load_cases


class ChannelTest(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()

    def test_same_wire_still_has_four_producers(self):
        result = classify(self.cases['shared_wire'])
        self.assertEqual(result['not_observed'], ())
        self.assertEqual(result['endpoints']['wire-one'],
                         ('loader', 'early-kernel', 'kernel-console', 'login-service'))

    def test_login_not_inferred_from_console_or_text(self):
        result = classify(self.cases['console_only'])
        self.assertEqual(result['observed']['kernel-console'], (3,))
        self.assertEqual(result['not_observed'], ('login-service',))
        self.assertEqual(result['unassigned'], (4,))

    def test_login_does_not_fill_earlier_rows(self):
        result = classify(self.cases['login_only'])
        self.assertEqual(result['observed']['login-service'], (1,))
        self.assertEqual(result['not_observed'], ('loader', 'early-kernel', 'kernel-console'))

    def test_retained_same_text_does_not_prove_same_channel(self):
        result = classify(self.cases['different_outputs'])
        self.assertEqual(result['observed']['early-kernel'], (2,))
        self.assertEqual(result['observed']['kernel-console'], (3,))
        self.assertEqual(result['endpoints']['wire-two'], ('kernel-console',))

    def test_bad_origin_binding_and_stale_or_reversed_records(self):
        for field, value in [('run', 'other-run'), ('source', 'stage-guessed-from-text'),
                             ('seq', 1)]:
            sample = copy.deepcopy(self.cases['shared_wire'])
            sample['records'][1][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                classify(sample)
