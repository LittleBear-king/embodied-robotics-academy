import itertools
import unittest
from matrix import Evidence, infer

class TestMatrix(unittest.TestCase):
    def test_grid_independent_by_per_column_sets(self):
        power = ({'power'}, {'reset','jump'})
        peripheral = ({'power','reset','jump'}, {'jump'})
        ram = ({'power','reset','jump'}, {'reset','jump'})
        backup = ({'power'}, {'power','reset','jump'})
        labels={'power','reset','jump'}
        for values in itertools.product((None,False,True),repeat=4):
            result=labels.copy()
            for x, table in zip(values,(power,peripheral,ram,backup)):
                if x is not None:
                    result.intersection_update(table[int(x)])
            rail,p,r,b=values
            if p is not None and r is not None and p!=r:
                result.discard('jump')
            self.assertEqual(set(infer(Evidence(values,'W',True))[1]), result)

    def test_examples(self):
        self.assertEqual(infer(Evidence((None,False,False,True),'W',True)),
                         ('ambiguous',('power','reset','jump')))
        self.assertEqual(infer(Evidence((True,False,False,True),'W',True)),
                         ('ambiguous',('reset','jump')))
        self.assertEqual(infer(Evidence((True,False,True,True),'W',True)),
                         ('one-in-model',('reset',)))
        self.assertEqual(infer(Evidence((False,False,False,True),'W',True)),
                         ('one-in-model',('power',)))
        self.assertEqual(infer(Evidence((True,True,True,True),'W',True)),
                         ('one-in-model',('jump',)))

    def test_scopes_and_conflicts(self):
        self.assertEqual(infer(Evidence((True,True,False,True),'W',True)),('conflict',()))
        self.assertEqual(infer(Evidence((True,True,False,True),'W',None)),('no-scope',()))
        self.assertEqual(infer(Evidence((True,True,False,True),'other',True)),('no-scope',()))
        self.assertEqual(infer(Evidence((True,False,False,True),'W',False)),('no-scope',()))

    def test_stricter_evidence_never_creates_a_case(self):
        for values in itertools.product((None,False,True),repeat=4):
            r=set(infer(Evidence(values,'W',True))[1])
            for i,x in enumerate(values):
                if x is None:
                    for value in (True,False):
                        revised=values[:i]+(value,)+values[i+1:]
                        self.assertLessEqual(set(infer(Evidence(revised,'W',True))[1]),r)
