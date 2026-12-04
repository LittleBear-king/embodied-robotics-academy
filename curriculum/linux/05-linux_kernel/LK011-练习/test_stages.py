import unittest
from stages import audit, fixture, load


class BootTests(unittest.TestCase):
    def setUp(self):
        self.d = load()

    def check(self,name):
        return audit(self.d['key'],fixture(self.d,name))

    def test_complete_is_only_loader_entry(self):
        self.assertEqual(self.check('complete'),
                         ['paper-loader-entry-confirmed-only',['F01','F02','F03','F04','L01'],[]])

    def test_later_stages_do_not_repair_missing_load(self):
        self.assertEqual(self.check('missing-load'),['missing:loaded',['F01','F02'],[]])

    def test_transfer_is_not_loader_entry(self):
        self.assertEqual(self.check('missing-entry')[0],'missing:loader-entry')

    def test_wrong_round_and_wrong_producer_stay_excluded(self):
        for name in ('wrong-round','wrong-producer'):
            self.assertEqual(self.check(name),
                             ['missing:loader-entry',['F01','F02','F03','F04'],['L01']])

    def test_explicit_failure_is_not_missing(self):
        self.assertEqual(self.check('explicit-fail')[0],'reported-failed:loaded')

    def test_wrong_order_and_duplicate(self):
        self.assertEqual(self.check('reordered')[0],'sequence-conflict:transfer')
        self.assertEqual(self.check('duplicate')[0],'ambiguous:loader-entry')

    def test_each_identity_slot_is_mandatory(self):
        for index in range(6):
            rows=fixture(self.d,'complete')
            rows[-1][0][index]='wrong'
            self.assertEqual(audit(self.d['key'],rows)[0],'missing:loader-entry')
