import unittest
from derivation import derive, load_cases, split_fragment


class DerivationTest(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()

    def test_same_order_two_consumer_rules(self):
        report = derive(self.cases['duplicates'])
        self.assertEqual(report['scalar'], ('service', 'board', 3))
        self.assertEqual(report['accumulated'], ('north', 'south', 'south'))
        self.assertEqual(report['tokens'][0], ('lesson_mode=basic', 'base'))
        self.assertEqual(report['tokens'][3], ('lesson_mode=service', 'board'))

    def test_late_token_after_separator_is_not_kernel_override(self):
        report = derive(self.cases['boundary'])
        self.assertEqual(report['scalar'], ('basic', 'base', 0))
        self.assertEqual(report['passed'], ('lesson_mode=service', 'demo'))
        self.assertEqual(report['separator'], 2)

    def test_replace_discards_previously_appended_fragments(self):
        report = derive(self.cases['replace'])
        self.assertEqual(report['scalar'], ('replacement', 'override', 0))
        self.assertEqual(report['accumulated'], ())
        self.assertEqual(report['replaced_sources'], ('base',))

    def test_unknown_and_invalid_are_not_promoted(self):
        report = derive(self.cases['warnings'])
        self.assertIsNone(report['scalar'])
        self.assertEqual(report['unknown'], ('lesson_future=x',))
        self.assertEqual(report['invalid'], ('lesson_mode=', 'lesson_hook'))

    def test_out_of_contract_fragment_is_rejected(self):
        for text in ["one='x y'", 'one=\nnext', 'one=$value', 'one=x;y']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                split_fragment(text)
