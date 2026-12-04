import unittest
from modes import audit, load


class ModeTests(unittest.TestCase):
    def setUp(self):
        self.d = load()

    def case(self,name):
        start, events = self.d['cases'][name]
        return audit(self.d['identity'],dict(identity=self.d['identity'],start=start,events=events))

    def test_wrapper_need_not_cross(self):
        self.assertEqual(self.case('plain')['edges'][0][-2:], ['user','user'])

    def test_call_crosses_twice(self):
        self.assertEqual([r[-2:] for r in self.case('call')['edges']],
                         [['user','kernel'],['kernel','user']])

    def test_irq_restores_prior_mode(self):
        self.assertEqual(self.case('irq-from-user')['endpoint'],'user')
        self.assertEqual(self.case('irq-from-kernel')['endpoint'],'kernel')

    def test_inner_irq_does_not_close_call(self):
        self.assertEqual([r[-2:] for r in self.case('interrupted-call')['edges']],
                         [['user','kernel'],['kernel','kernel'],['kernel','kernel'],['kernel','user']])

    def test_gap_or_conflict_is_not_endpoint(self):
        for name, status in [('missing-return','open-boundary'),('wrong-return','event-conflict'),
                             ('unknown-start','unknown-start')]:
            result = self.case(name)
            self.assertEqual((result['status'],result['endpoint']),(status,None))

    def test_every_identity_field_required(self):
        for idx in range(4):
            key = self.d['identity'][:]
            key[idx] += '-other'
            self.assertEqual(audit(self.d['identity'],dict(identity=key,start='user',events=[]))['status'],
                             'identity-mismatch')

    def test_wrong_exit_kind_rejected_even_same_key(self):
        result = audit(self.d['identity'],dict(identity=self.d['identity'],start='user',
                                               events=[['enter-call','A'],['exit-irq','A']]))
        self.assertEqual(result['status'],'event-conflict')
