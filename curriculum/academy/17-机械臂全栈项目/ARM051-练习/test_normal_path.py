from fractions import Fraction as Q
from itertools import product, permutations
import unittest
from normal_path_model import keypoints

I=((1,0,0),(0,1,0),(0,0,1))
Y=((0,0,1),(0,1,0),(-1,0,0))

def inv_transform(m,p,t):
    return tuple(sum(m[i][j]*(p[i]-t[i]) for i in range(3)) for j in range(3))

def rotate_offset(m,r):
    # Assemble linear combinations of columns, not model row dot products.
    return tuple(sum(component * column[i] for component,column in zip(r,zip(*m))) for i in range(3))

class Review(unittest.TestCase):
    def test_first_hand_example(self):
        got=keypoints(Y,(10,20,30),(2,3,4),(0,0,1),(1,0,2),I,(0,0,2),3,2)
        self.assertEqual(got.normal_base,(1,0,0))
        self.assertEqual(got.tcp,((17,23,28),(14,23,28),(16,23,28)))
        self.assertEqual(got.flange,((17,23,26),(14,23,26),(16,23,26)))

    def test_inverse_oracle_grid(self):
        cases=0
        for perm,sgn in product(permutations(range(3)),product((-1,1),repeat=3)):
            inversions=sum(perm[i]>perm[j] for i in range(3) for j in range(i+1,3))
            if (-1)**inversions*sgn[0]*sgn[1]*sgn[2] != 1:
                continue
            m=tuple(tuple(sgn[i]*int(j==perm[i]) for j in range(3)) for i in range(3))
            for n,d,t in product(((0,0,1),(Q(3,5),Q(4,5),0)),
                                 ((1,3),(3,2),(Q(3,2),1)),((0,0,0),(10,-7,6))):
                p=(2,3,4)
                r=(1,2,3)
                got=keypoints(m,t,p,n,n,Y,r,*d)
                expected=tuple(tuple(p[j]+dist*n[j] for j in range(3)) for dist in (d[0],0,d[1]))
                local=tuple(inv_transform(m,x,t) for x in got.tcp)
                self.assertEqual(local,expected)
                self.assertEqual(inv_transform(m,got.normal_base,(0,0,0)),n)
                tool_shift=rotate_offset(Y,r)
                self.assertEqual(tuple(tuple(x[i]+tool_shift[i] for i in range(3)) for x in got.flange),
                                 got.tcp)
                for u in (0,Q(1,4),Q(3,4),1):
                    for a,b,intended in ((local[0],local[1],(1-u)*d[0]),
                                         (local[1],local[2],u*d[1])):
                        pos=tuple((1-u)*x+u*y for x,y in zip(a,b))
                        self.assertEqual(sum((x-y)*z for x,y,z in zip(pos,p,n)),intended)
                        self.assertGreaterEqual(intended,0)
                cases+=1
        self.assertEqual(cases,288)

    def test_separate_tool_rotation(self):
        r=(1,0,0)
        got=keypoints(I,(0,0,0),(3,3,3),(0,1,0),(0,2,0),Y,r,2,3)
        self.assertEqual(got.normal_base,(0,1,0))
        self.assertEqual(got.flange[1],(3,3,4))

    def test_invalid_scope(self):
        args=[I,(0,0,0),(0,0,0),(0,0,1),(0,0,1),I,(0,0,0),2,2]
        for idx, bad in ((0,((1,0,0),(0,1,0),(0,0,-1))), (3,(0,0,0)), (3,(0,0,2)),
                         (4,(0,0,-1)),(4,(1,0,0)),(5,((1,0,0),(1,0,0),(0,0,1))),
                         (7,0),(7,True),(8,-1),(2,(0.5,0,0))):
            mutated=args.copy()
            mutated[idx]=bad
            with self.assertRaises(ValueError):
                keypoints(*mutated)
if __name__ == "__main__":
    unittest.main()
