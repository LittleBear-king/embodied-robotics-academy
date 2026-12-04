import unittest
from views import audit,load


class ViewTests(unittest.TestCase):
    def setUp(self):
        self.d=load()

    def test_base(self):
        self.assertEqual(audit(self.d),'paper-console-visibility-only')

    def test_registration_is_not_output(self):
        del self.d['rows'][2]
        self.assertEqual(audit(self.d),'missing:message:early')

    def test_generation_is_not_capture(self):
        del self.d['rows'][3]
        self.assertEqual(audit(self.d),'missing:receive:early')

    def test_foreign_round_or_route_cannot_join(self):
        for idx in (0,3):
            d=load()
            if idx==0:
                d['rows'][3][idx][-1]='round-1'
            else:
                d['rows'][3][idx]='other'
            self.assertEqual(audit(d),'missing:receive:early')

    def test_marker_mismatch_not_silence(self):
        self.d['rows'][3][-1]='different'
        self.assertEqual(audit(self.d),'marker-conflict:early')

    def test_normal_output_does_not_prove_retirement(self):
        del self.d['rows'][5]
        self.assertEqual(audit(self.d),'missing:retire:early')

    def test_order_and_duplicate(self):
        self.d['rows'][3][-2]=25
        self.assertEqual(audit(self.d),'order-conflict:receive:early')
        self.d=load()
        self.d['rows'].append(self.d['rows'][3][:])
        self.assertEqual(audit(self.d),'ambiguous:receive:early')
