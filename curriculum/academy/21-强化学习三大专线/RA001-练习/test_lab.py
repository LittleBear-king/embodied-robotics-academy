import unittest
from fractions import Fraction as F
from itertools import product
from lab import S, best, blind_expected, completion_target, episode, oracle, qvalue, step


class Model(unittest.TestCase):
    def test_initial_outcomes(self):
        self.assertEqual((2,-1),(qvalue(S(1,False),'finish'),qvalue(S(1,False),'prepare')))
        self.assertEqual((2,5),(qvalue(S(2,False),'finish'),qvalue(S(2,False),'prepare')))

    def test_trace(self):
        self.assertEqual([('prepare',-1),('finish',6)],
                  [(r['action'],r['reward']) for r in episode(2,oracle)])
        self.assertEqual([('finish',2)],
                  [(r['action'],r['reward']) for r in episode(1,oracle)])

    def test_independent_exhaustive_oracle(self):
        # Exhaustive open-loop plans suffice here because dynamics are deterministic.
        for h, ready in product(range(1,7),(False,True)):
            payoffs=[]
            for plan in product(('prepare','finish'), repeat=h):
                s,total=S(h,ready),0
                for a in plan:
                    reward,s,_=step(s,a)
                    total+=reward
                    if s is None:
                        break
                payoffs.append(total)
            self.assertEqual(max(payoffs),best(S(h,ready)))

    def test_blind(self):
        for n in range(21):
            self.assertEqual(blind_expected(F(1,2), F(n,20)), 2)
        self.assertEqual(blind_expected(F(3,4),1), F(7,2))
        self.assertEqual(blind_expected(F(1,4),1), F(1,2))

    def test_truncated(self):
        cut=episode(2,oracle,1)[-1]
        self.assertEqual((False,True,[1,True]),
                         (cut['terminated'],cut['truncated'],cut['after']))
        self.assertEqual(completion_target(cut,6),5)
        with self.assertRaises(ValueError):
            completion_target(cut,None)

    def test_termination_at_same_boundary(self):
        end=episode(1,lambda s:'prepare',1)[-1]
        self.assertEqual((True,False,None,'deadline'),
                         (end['terminated'],end['truncated'],end['after'],end['reason']))
        self.assertEqual(completion_target(end,777),-1)

    def test_invalid(self):
        for args in [(0,False),(True,True),(2,1)]:
            with self.assertRaises(ValueError): S(*args)
        with self.assertRaises(ValueError): step(S(1,False),'reset')
        with self.assertRaises(ValueError): episode(2,oracle,0)

if __name__ == '__main__':
    unittest.main()
