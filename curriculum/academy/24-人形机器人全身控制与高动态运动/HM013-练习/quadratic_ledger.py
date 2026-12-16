"""Abstract quadratic forms on paper; no robot model, dynamics, or devices."""
from fractions import Fraction as F

W = (F(2), F(3))
READOUTS = ((1,1),(0,1))
SHADOW = ((1,1),(1,1))


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def pair(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def score(readouts,v):
    return sum(w*pair(row,v)**2 for w,row in zip(W,readouts,strict=True))/2


def gram(readouts):
    return tuple(tuple(sum(w*row[i]*row[j] for w,row in zip(W,readouts,strict=True))
                       for j in range(2)) for i in range(2))


def by_values(readouts):
    a=score(readouts,(1,0))
    b=score(readouts,(0,1))
    cross=score(readouts,(1,1))-a-b
    return ((2*a,cross),(cross,2*b))


def determinant(m):
    return m[0][0]*m[1][1]-m[0][1]*m[1][0]


def main():
    regular=gram(READOUTS)
    shadow=gram(SHADOW)
    require(regular==by_values(READOUTS)==((2,2),(2,5)), "regular")
    require(shadow==by_values(SHADOW)==((5,5),(5,5)), "shadow")
    require(determinant(regular)==6 and determinant(shadow)==0, "rank")
    require(score(READOUTS,(1,-1))==F(3,2) and score(SHADOW,(1,-1))==0, "null witness")
    require(score(READOUTS,(1,1))==F(11,2), "mixed term")
    # Old paper coordinates are (2a,b); the same score, not a new object.
    scaled=tuple((2*x,y) for x,y in READOUTS)
    require(gram(scaled)==by_values(scaled)==((8,4),(4,5)), "coordinate scale")
    for a,b in ((1,1),(1,-1),(0,2)):
        require(score(scaled,(a,b))==score(READOUTS,(2*a,b)), "same scalar")
    print("regular=2,2;2,5 shadow=5,5;5,5 scaled=8,4;4,5")
    print("det_regular=6 det_shadow=0 mixed_score=11/2 shadow_null=0")
    print("checks=coefficient_vs_values,off_diagonal,rank_loss,coordinate_congruence")


if __name__ == "__main__":
    main()
