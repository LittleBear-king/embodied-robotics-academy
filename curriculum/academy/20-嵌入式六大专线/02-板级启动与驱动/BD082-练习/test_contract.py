import itertools
import unittest
from dataclasses import replace
from contract import Witness, compare

class TestContract(unittest.TestCase):
    def test_reference_matrix(self):
        n=0
        flags={'admitted':set(),'arrived':{'transfer'},'complete':{'transfer','effect'}}
        keys=('owner','clock','scope','semantics')
        for evidence, milestone in itertools.product(itertools.product((True,False,None),repeat=4),
                                                       (*flags,None)):
            required={'transfer','effect'}
            missing=tuple(k for k,v in zip(keys,evidence) if v is None)
            failed=tuple(k for k,v in zip(keys,evidence) if v is False)
            if milestone is None:
                missing+=('milestone',)
            elif not required.issubset(flags[milestone]):
                failed+=('milestone',)
            expected='incompatible' if failed else 'unproven' if missing else 'eligible'
            self.assertEqual(compare(Witness('toy-low','W',milestone,evidence),'W'),
                             (expected,failed,missing))
            n+=1
        self.assertEqual(n,324)

    def test_layer_titles_not_proof(self):
        base=Witness('toy-low','W','complete',(True,)*4)
        self.assertEqual(compare(base,'W'),compare(replace(base,path='toy-hal'),'W'))
        self.assertEqual(compare(replace(base,path='toy-hal',phase='admitted'),'W'),
                         ('incompatible',('milestone',),()))

    def test_unknown_and_wrong_scope(self):
        base=Witness('toy-hal','W',None,(True,False,None,True))
        self.assertEqual(compare(base,'W'),('incompatible',('clock',),('scope','milestone')))
        self.assertEqual(compare(base,'other'),('unmatched',(),()))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            compare(Witness('toy-hal','W','other',(True,)*4),'W')
        with self.assertRaises(ValueError):
            compare(Witness('toy-low','W','complete',(True,True,True,1)),'W')
