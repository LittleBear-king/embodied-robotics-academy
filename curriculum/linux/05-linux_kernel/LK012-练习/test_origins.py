import unittest
from origins import audit,load


class OriginTests(unittest.TestCase):
    def setUp(self):
        self.d=load()

    def result(self):
        return audit(self.d)['result']

    def test_equal_token_keeps_occurrence_identity(self):
        self.assertEqual(audit(self.d),{'result':'paper-origin-and-receipt-only',
                                       'origin':['entry',0],'outcome':'noted'})

    def test_unknown_source_and_wrong_value(self):
        self.d['ledger'][2][1]='unlisted'
        self.assertEqual(self.result(),'unresolved-origin:2')
        self.d=load()
        self.d['ledger'][2][-1]='paper.mode=other'
        self.assertEqual(self.result(),'origin-conflict:2')

    def test_removed_token_changes_sequence(self):
        self.d['records'][0][-1].pop(2)
        self.assertEqual(self.result(),'sequence-conflict:handoff')

    def test_any_identity_field_keeps_capture_out(self):
        for idx in range(6):
            self.d=load()
            self.d['records'][1][0][idx]='other'
            self.assertEqual(self.result(),'missing:capture')

    def test_capture_does_not_imply_consumer(self):
        self.d['records'].pop()
        self.assertEqual(self.result(),'text-aligned:missing-consumer')

    def test_consumer_token_does_not_replace_position(self):
        self.d['records'][2][-1]['slot']=1
        self.assertEqual(self.result(),'consumer-conflict')

    def test_duplicate_receipt_not_selected(self):
        self.d['records'].append(self.d['records'][1][:])
        self.assertEqual(self.result(),'ambiguous:capture')

    def test_missing_handoff_with_capture_retained(self):
        self.d['records'].pop(0)
        self.assertEqual(self.result(),'missing:handoff')
