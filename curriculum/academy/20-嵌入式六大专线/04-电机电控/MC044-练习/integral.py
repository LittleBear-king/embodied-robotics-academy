"""In-memory synthetic timing, no timers, devices or I/O."""
from itertools import product
from fractions import Fraction as F
import unittest


def replay(errors, kp, ki, h, x0, policy):
    if policy not in ("use-before","use-after"):
        raise ValueError("policy")
    if any(type(v) not in (int,F) for v in (kp,ki,h,x0,*errors)) or h<=0 or min(kp,ki)<0:
        raise ValueError("rational contract")
    state = x0
    result = []
    for e in errors:
        old = state
        state += ki*h*e
        selected = old if policy == "use-before" else state
        result.append((old,state,kp*e+selected))
    return result


class Lab(unittest.TestCase):
    def test_gold(self):
        args=(1,2,F(1,2),3)
        errors=(2,-1,0,1)
        self.assertEqual(replay(errors,*args,"use-before"),
                         [(3,5,5),(5,4,4),(4,4,4),(4,5,5)])
        self.assertEqual(replay(errors,*args,"use-after"),
                         [(3,5,7),(5,4,3),(4,4,4),(4,5,6)])
        self.assertEqual(replay((),*args,"use-after"),[])
        for key in ((1,1,0,0,"use-after"),(1,-1,1,0,"use-before"),
                    (1,1,1,False,"use-after"),(1,1,1,0,"other")):
            with self.assertRaises(ValueError):
                replay((1,),*key)
        with self.assertRaises(ValueError):
            replay((None,),*args,"use-before")

    def test_independent_prefix(self):
        n=0
        for errors,kp,ki,h,x0 in product(product((-1,0,2),repeat=4),
                                             (0,1),(0,2),(F(1,4),1),(-3,0,2)):
            early=replay(errors,kp,ki,h,x0,"use-before")
            late=replay(errors,kp,ki,h,x0,"use-after")
            for i,e in enumerate(errors):
                old=x0+sum(errors[:i])*ki*h
                new=x0+sum(errors[:i+1])*ki*h
                self.assertEqual(early[i],(old,new,kp*e+old))
                self.assertEqual(late[i],(old,new,kp*e+new))
                self.assertEqual(late[i][-1]-early[i][-1],ki*h*e)
            n+=1
        self.assertEqual(n,1944)

    def test_same_policy_split(self):
        args=(2,3,F(1,5),F(-1,2))
        data=(1,-2,3,0)
        for policy in ("use-before","use-after"):
            full=replay(data,*args,policy)
            for cut in range(1,len(data)):
                front=replay(data[:cut],*args,policy)
                tail=replay(data[cut:],*args[:-1],front[-1][1],policy)
                self.assertEqual(front+tail,full)


if __name__ == "__main__":
    unittest.main()
