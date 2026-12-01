"""Exact two-dimensional covariance and projection on synthetic samples."""
from fractions import Fraction as Q
import unittest


def sample_cov(rows):
    n = len(rows)
    if n < 2 or any(len(row) != 2 for row in rows):
        raise ValueError("two or more paired 2D samples required")
    means = tuple(sum(Q(row[k]) for row in rows)/n for k in (0,1))
    return tuple(tuple(sum((Q(row[i])-means[i])*(Q(row[j])-means[j])
                           for row in rows)/(n-1) for j in (0,1)) for i in (0,1))


def checked(matrix):
    if len(matrix) != 2 or any(len(row) != 2 for row in matrix):
        raise ValueError("two-dimensional matrix required")
    (a,b),(c,d) = tuple(tuple(Q(v) for v in row) for row in matrix)
    if b != c:
        raise ValueError("not symmetric")
    if a < 0 or d < 0 or a*d < b*b:
        raise ValueError("not positive semidefinite")
    return a,b,d


def projection(matrix, direction):
    a,b,d = checked(matrix)
    x,y = map(Q,direction)
    denom = x*x+y*y
    if not denom:
        raise ValueError("zero direction")
    contributions = a*x*x/denom, 2*b*x*y/denom, d*y*y/denom
    return sum(contributions), contributions


def independently_projected_sample(rows, direction):
    a,b = map(Q,direction)
    if not a*a+b*b or len(rows) < 2:
        raise ValueError("undefined sample or direction")
    z = [a*x+b*y for x,y in rows]
    # Independent pairwise identity: sum_{i<j}(z_i-z_j)^2 = n sum_i(z_i-mean)^2.
    return sum((x-y)**2 for i,x in enumerate(z) for y in z[i+1:])/(
        len(z)*(len(z)-1)*(a*a+b*b))


SAMPLES = ((12, -1),(8,-5),(12,-3),(8,-3),(10,-3))
SIGMA = ((Q(4),Q(2)),(Q(2),Q(2)))
DIRECTIONS = ((1,0),(1,1),(1,-1))


class Checks(unittest.TestCase):
    def test_sample_matrix_and_three_projections(self):
        self.assertEqual(sample_cov(SAMPLES),SIGMA)
        for direction,value in zip(DIRECTIONS,(4,5,1)):
            self.assertEqual(projection(SIGMA,direction)[0],value)
            self.assertEqual(independently_projected_sample(SAMPLES,direction),value)

    def test_center_and_sign_rules(self):
        translated = tuple((x+80,y-71) for x,y in SAMPLES)
        self.assertEqual(sample_cov(translated), SIGMA)
        reflected = tuple((x,-y) for x,y in SAMPLES)
        ref = sample_cov(reflected)
        self.assertEqual(ref,((4,-2),(-2,2)))
        self.assertEqual(projection(ref,(1,1))[0],1)
        self.assertEqual(projection(ref,(1,-1))[0],5)
        self.assertEqual(projection(SIGMA,(-7,-7))[0],5)

    def test_diagonal_approximation_misses_both(self):
        for direction, cross in (((1,1),2),((1,-1),-2)):
            v,parts = projection(SIGMA,direction)
            self.assertEqual(parts,(2,cross,1))
            self.assertEqual(projection(((4,0),(0,2)),direction)[0],3)
            self.assertEqual(v-3,cross)

    def test_reject_non_psd_even_with_positive_axes(self):
        m = ((1,2),(2,1))
        for direction in ((1,0),(1,1),(1,-1)):
            with self.assertRaisesRegex(ValueError,"semidefinite"):
                projection(m,direction)

    def test_semidefinite_rank_one_retained(self):
        self.assertEqual(projection(((1,1),(1,1)),(1,-1))[0],0)
        self.assertEqual(projection(((1,1),(1,1)),(1,1))[0],2)
        with self.assertRaises(ValueError):
            projection(((0,1),(1,1)),(1,1))

    def test_reject_bad_shape_asymmetry_and_zero_direction(self):
        for m in (((1,0),(1,1)),((1,0,0),(0,1,0)),((-1,0),(0,1))):
            with self.assertRaises(ValueError):
                projection(m,(1,1))
        with self.assertRaises(ValueError):
            projection(SIGMA,(0,0))
        with self.assertRaises(ValueError):
            sample_cov([(1,2)])


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--demo"]:
        print("paired sample covariance", sample_cov(SAMPLES))
        for e in DIRECTIONS:
            variance, parts = projection(SIGMA,e)
            print(e, "parts", parts, "variance", variance,
                  "direct sample variance", independently_projected_sample(SAMPLES,e))
    else:
        unittest.main()
