"""Paper points only: exact constraint rank versus admissible finite paths."""
from fractions import Fraction as Q
import unittest

A, D = (Q(0), Q(0)), (Q(2), Q(0))
NORMAL = (0, 1, 2, 1)
ALIGNED = (1, 0, 3, 0)


def dist2(p, q):
    return sum((a-b)**2 for a,b in zip(p,q))


def constraints(x, brace=False):
    b, c = x[:2], x[2:]
    result = (dist2(A,b)-1, dist2(b,c)-4, dist2(c,D)-1)
    return result + (dist2(A,c)-5,) if brace else result


def jacobian(x, brace=False):
    b, c = x[:2], x[2:]
    bx, by = b
    cx, cy = c
    rows = ((bx,by,0,0),(bx-cx,by-cy,cx-bx,cy-by),(0,0,cx-2,cy))
    return rows + ((0,0,cx,cy),) if brace else rows


def rank(rows):
    a = [list(map(Q,row)) for row in rows]
    n = 0
    for i in range(len(a[0])):
        pivot = next((j for j in range(n,len(a)) if a[j][i]),None)
        if pivot is None:
            continue
        a[n],a[pivot] = a[pivot],a[n]
        z = a[n]
        for j in range(n+1,len(a)):
            s = a[j][i]/z[i]
            a[j] = [v-s*w for v,w in zip(a[j],z)]
        n += 1
    return n


def parallelogram(t):
    t = Q(t)
    x,y = (1-t*t)/(1+t*t), (2*t)/(1+t*t)
    return x,y,2+x,y


class Tests(unittest.TestCase):
    def test_regular_and_brace(self):
        self.assertEqual(constraints(NORMAL,True),(0,0,0,0))
        self.assertEqual(rank(jacobian(NORMAL)),3)
        self.assertEqual(rank(jacobian(NORMAL,True)),4)

    def test_alignment_rank(self):
        self.assertEqual(constraints(ALIGNED),(0,0,0))
        self.assertEqual(rank(jacobian(ALIGNED)),2)
        self.assertEqual(constraints(ALIGNED,True)[-1],4)

    def test_finite_path(self):
        pts = [parallelogram(t) for t in (0,Q(1,20),Q(-1,20),1)]
        self.assertEqual((pts[0],pts[-1]),(ALIGNED,NORMAL))
        self.assertTrue(all(constraints(p)==(0,0,0) for p in pts))
        self.assertNotEqual(pts[1],pts[2])

    def test_kernel_is_not_finite_motion(self):
        self.assertTrue(all(row[3]==0 for row in jacobian(ALIGNED)))
        trial = (1,0,3,Q(1,10))
        self.assertEqual(constraints(trial),(0,Q(1,100),Q(1,100)))

    def test_braced_intersections_independent(self):
        for sx in (1,-1):
            for sy in (1,-1):
                self.assertEqual(constraints((0,sx,2,sy),True),
                                 (0,0 if sx==sy else 4,0,0))
        self.assertEqual(constraints(parallelogram(Q(9,10)),True)[-1],
                         4*Q(19,181))


if __name__ == "__main__":
    unittest.main(verbosity=2)
