import unittest
from replay import BASE, concept


class ConceptTests(unittest.TestCase):
    def text(self, name):
        return (BASE / (name + '.dts')).read_text(encoding='utf-8')

    def test_positive(self):
        self.assertEqual(concept(self.text('good')), ('shape-accepted', 'rule-accepted'))

    def test_broken_short_circuits_rule(self):
        self.assertEqual(concept(self.text('broken')), ('shape-rejected', 'not-reached'))

    def test_rule_can_fail_after_shape(self):
        self.assertEqual(concept(self.text('wrong-contract')),
                         ('shape-accepted', 'rule-rejected'))

    def test_wrong_identity_is_not_pass(self):
        self.assertEqual(concept(self.text('good').replace('paper-meter', 'different')),
                         ('shape-accepted', 'not-selected'))

    def test_full_text_not_just_good_prefix(self):
        self.assertEqual(concept(self.text('good') + 'extra'),
                         ('shape-rejected', 'not-reached'))

    def test_other_allowed_value(self):
        self.assertEqual(concept(self.text('good').replace('<4>', '<2>')),
                         ('shape-accepted', 'rule-accepted'))
