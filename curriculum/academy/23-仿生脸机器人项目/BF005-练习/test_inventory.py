import unittest
from dataclasses import replace
from inventory import audit, samples

class Test(unittest.TestCase):
    def setUp(self):
        self.goals,self.cases=samples()
    def test_separate_bus(self):
        self.assertEqual(set(audit(self.cases['separate_bus_same_id'],self.goals).values()),{'matched_for_observation_only'})
    def test_collision_scope(self):
        a=audit(self.cases['address_collision'],self.goals)
        self.assertEqual([a['lip_left'],a['neck_yaw'],a['lip_right']],['identity_collision','identity_collision','matched_for_observation_only'])
    def test_fault_matrix(self):
        for key,state in [('unknown_address','incomplete_mapping'),('stale_epoch','epoch_unverified'),('unclear_permit','permission_unverified'),('label_reuse','identity_collision'),('missing','missing_semantic')]:
            self.assertEqual(audit(self.cases[key],self.goals)['lip_right'],state,key)
    def test_ambiguous_semantic_not_resolved_by_last(self):
        x=self.cases['separate_bus_same_id']; duplicate=replace(x[0],address=99)
        self.assertEqual(audit([duplicate,*x],self.goals)['lip_left'],'ambiguous_semantic')
    def test_no_unexpected_by_assumption(self):
        self.assertEqual(audit(self.cases['unexpected'],self.goals)['experimental'],'unexpected_semantic')
