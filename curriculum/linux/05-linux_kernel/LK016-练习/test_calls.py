import unittest
from calls import audit,load


class CallTests(unittest.TestCase):
    def setUp(self):
        self.d=load()

    def test_baseline(self):
        self.assertEqual(audit(self.d),'paper-initcall-evidence-only')

    def test_return_zero_does_not_certify_resource(self):
        self.d['records'].pop(2)
        self.assertEqual(audit(self.d),'missing:index:ready')

    def test_old_ready_not_accepted(self):
        self.d['records'][2][0][-1]='boot-1'
        self.assertEqual(audit(self.d),'missing:index:ready')

    def test_late_ready_does_not_retroactively_satisfy(self):
        self.d['records'][2][3]=45
        self.assertEqual(audit(self.d),'readiness-outside-window')

    def test_return_failure_distinct_from_absence(self):
        self.d['records'][1][-1]=-7
        self.assertEqual(audit(self.d),'provider-nonzero')
        self.d=load()
        self.d['records'].pop(1)
        self.assertEqual(audit(self.d),'missing:indexer:return')

    def test_wrong_owner(self):
        self.d['records'][2][-1]='other'
        self.assertEqual(audit(self.d),'wrong-provider')

    def test_level_or_actual_order(self):
        self.d['items']['meter']['level']=1
        self.assertEqual(audit(self.d),'order-conflict:consumer-start')
        self.d=load()
        self.d['records'][3][3]=15
        self.assertEqual(audit(self.d),'order-conflict:consumer-start')

    def test_consumer_return_is_independent(self):
        self.d['records'][-1][-1]=-3
        self.assertEqual(audit(self.d),'consumer-nonzero')

    def test_ambiguous_readiness(self):
        self.d['records'].append(self.d['records'][2][:])
        self.assertEqual(audit(self.d),'ambiguous:index:ready')
