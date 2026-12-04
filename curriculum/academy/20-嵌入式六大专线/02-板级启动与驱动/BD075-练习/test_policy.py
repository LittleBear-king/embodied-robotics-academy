from itertools import product
import unittest
from policy import Evidence, decide

class TestPolicy(unittest.TestCase):
    def test_independent_matrix(self):
        n=0
        cases=(
            (('V1','admission','BUSY'),'contention'),
            (('V1','result','LATE'),'no-result'),
            (('V1','validation','WRONG'),'configuration'),
            (('V1','termination','BUSY'),'stop-unsure'),
            (('V2','admission','BUSY'),'unknown')
        )
        for (key,label),effect,fresh,dupe,time,attempts in product(
            cases,('none','applied','unknown'),(False,True),(False,True),range(4),range(3)):
            if label=='configuration':
                action='correct-input'
            elif label=='stop-unsure':
                action='keep-isolated'
            elif label=='unknown':
                action='review'
            elif effect=='applied':
                action='reconcile'
            elif not fresh or (effect,dupe)==('unknown',False):
                action='verify-state'
            elif time in {0,1} or attempts==0:
                action='return-bounded'
            else:
                action='eligible-once'
            self.assertEqual(decide(Evidence(key,effect,fresh,dupe,time,attempts)), (label,action,key))
            n+=1
        self.assertEqual(n,720)

    def test_examples(self):
        key=('V1','result','LATE')
        self.assertEqual(decide(Evidence(key,'unknown',True,False,3,1))[1],'verify-state')
        self.assertEqual(decide(Evidence(key,'unknown',True,True,2,1))[1],'eligible-once')
        self.assertEqual(decide(Evidence(key,'none',True,False,1,1))[1],'return-bounded')
        self.assertEqual(decide(Evidence(key,'applied',True,True,9,9))[1],'reconcile')

    def test_scope_changes_same_word(self):
        for layer,kind,action in (('termination','stop-unsure','keep-isolated'),
                                  ('admission','contention','eligible-once')):
            key=('V1',layer,'BUSY')
            self.assertEqual(decide(Evidence(key,'none',True,False,2,1)),(kind,action,key))

    def test_invalid_evidence(self):
        with self.assertRaises(ValueError):
            decide(Evidence(('V1','admission','BUSY'),'none',True,False,True,1))
        with self.assertRaises(ValueError):
            decide(Evidence(('V1','result','LATE'),'unexamined',True,False,2,1))
