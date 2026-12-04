from fractions import Fraction as F
from itertools import permutations,product
from math import comb
import unittest
from audit import interaction,random_hit,report,selected_dev_fresh,staged,winner_table


def max_by_binomial(m,n):
    # Expected maximum of m sample averages of n independent fair signs.
    prev=total=F(0)
    for j in range(n+1):
        cum=F(sum(comb(n,k) for k in range(j+1)),2**n)**m
        total+=F(2*j-n,n)*(cum-prev)
        prev=cum
    return total


class Verify(unittest.TestCase):
    def test_trial_count_imbalance(self):
        for a,b in product(range(1,6),repeat=2):
            an,bn=F(1,2**a),F(1,2**b)
            expected1=(1-an)*bn
            expected2=(1-bn)*an
            tie=an*bn+(1-an)*(1-bn)
            self.assertEqual(winner_table(a,b),(expected1,expected2,tie))
        self.assertEqual(report()["unequal_trials_A_B_tie_A_split"],["15/32","1/32","1/2","23/32"])

    def test_order_statistic_and_fresh(self):
        for m,n in product(range(1,5),range(1,4)):
            dev,fresh,length=selected_dev_fresh(m,n)
            self.assertEqual(dev,max_by_binomial(m,n))
            self.assertEqual(fresh,0)
            self.assertEqual(length,2**(m*n+1))
        self.assertEqual(report()["selection_development_fresh_cases"],["7/8","0","32"])
        self.assertEqual(report()["selection_two_repeats"],["87/128","0","512"])

    def test_full_outer_vectors_and_leaky_reselection(self):
        for m in range(1,5):
            locked=leaky=0
            count=0
            for both in product((-1,1),repeat=2*m):
                dev,fresh=both[:m],both[m:]
                selected=max(range(m),key=lambda j:dev[j])
                locked+=fresh[selected]
                leaky+=max(fresh)
                count+=1
            self.assertEqual(F(locked,count),0)
            self.assertEqual(F(leaky,count),1-F(2,2**m))

    def test_random_hits_independent_cartesian(self):
        count=0
        for n in range(1,6):
            for m in range(5):
                for k in range(n+1):
                    hits=sum(any(i<k for i in seq) for seq in product(range(n),repeat=m))
                    self.assertEqual(random_hit(n,m,k),F(hits,n**m))
                    count+=1
        self.assertEqual(count,100)

    def test_staging_invariance_and_reversal(self):
        rows=(("A",8,8),("B",5,7),("C",2,12),("D",1,3))
        expected={"winner":"A","winner_full_score":8,"oracle_winner":"C","oracle_score":12,
                  "used_cost":16,"exhaustive_cost":24,"pruned_ids":["C","D"]}
        for perm in permutations(rows):
            self.assertEqual(staged(perm,2,2,6),expected)
        self.assertEqual(staged(rows,3,2,6)["winner"],"C")
        self.assertEqual(staged(rows,3,2,6)["used_cost"],20)

    def test_factorial_additivity_oracle(self):
        seen=0
        for b,x,y,z in product(range(-1,3),repeat=4):
            cells={(0,0):b,(1,0):b+x,(0,1):b+y,(1,1):b+x+y+z}
            self.assertEqual(interaction(cells),z)
            seen+=1
        self.assertEqual(seen,256)

    def test_bad_inputs(self):
        for fn,args in ((winner_table,(0,2)),(selected_dev_fresh,(8,8)),
                        (random_hit,(1,1,2)),(interaction,({(0,0):1},)),
                        (staged,([("D",1,1),("D",0,0)],1,1,2))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
