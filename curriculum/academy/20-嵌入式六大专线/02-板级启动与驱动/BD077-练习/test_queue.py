from itertools import product
import unittest
from queue_model import Request, admit, reconsider

class TestQueue(unittest.TestCase):
    def test_independent_admission_matrix(self):
        n=0
        for state, strategy, same, fresh, room in product(
            ('off','warming','ready'),('deny','defer'),(False,True),(False,True),(False,True)):
            row=Request('q','G' if same else 'old',4)
            accepted={('off','defer'),('warming','defer')} if room else set()
            expected=('stale' if not same else 'expired' if not fresh
                      else 'eligible' if state=='ready'
                      else 'queued' if (state,strategy) in accepted
                      else 'full' if strategy=='defer' else 'denied')
            self.assertEqual(admit(row, 'G', state, strategy, 4 if fresh else 5,int(room)), expected)
            n+=1
        self.assertEqual(n,48)

    def test_reconsider_stable_order(self):
        rows=(Request('a','G',6),Request('b','G',5),Request('c','old',9),Request('d','G',7))
        self.assertEqual(reconsider(rows,'G','ready',6,1),
                         ((('a','eligible'),('b','expired'),('c','stale')), (rows[3],)))
        self.assertEqual(reconsider(rows,'G','off',6,4),
                         ((('b','expired'),('c','stale')),(rows[0],rows[3])))

    def test_no_retroactive_acceptance(self):
        row=Request('a','G',2)
        self.assertEqual(admit(row,'G','off','deny',0,3),'denied')
        self.assertEqual(reconsider((),'G','ready',1,5),((),()))
        self.assertEqual(reconsider((row,),'G','warming',2,1),((),(row,)))
        self.assertEqual(reconsider((row,),'G','ready',3,1),((('a','expired'),),()))

    def test_invalid(self):
        a=Request('a','G',2)
        with self.assertRaises(ValueError):
            admit(a,'G','other','defer',1,1)
        with self.assertRaises(ValueError):
            reconsider((a,a),'G','ready',1,1)
