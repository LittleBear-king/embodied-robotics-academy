from fractions import Fraction as F
from itertools import product


def require(ok, label):
    if not ok:
        raise ValueError(label)


def value(u,v):
    require(abs(u) <= 1 and abs(v) <= 1, "outside paper fixture")
    return (1+u)/(2+v)


def affine(u,v):
    return F(1,2)+u/2-v/4


def remainder(u,v):
    return v*(v-2*u)/(4*(2+v))


def main():
    errors = []
    for r in map(F,("1/2","1/4","1/8")):
        samples = (-r,-r/2,F(0),r/2,r)
        observed = []
        for u,v in product(samples,repeat=2):
            e = value(u,v)-affine(u,v)
            require(e == remainder(u,v), "direct minus affine versus factored residual")
            bound = 3*r*r/(4*(2-r))
            require(abs(e) <= bound, "uniform square bound")
            observed.append(abs(e))
        require(max(observed) == bound, "attained at signed corner")
        errors.append(max(observed))
        require(value(r/2,r) == affine(r/2,r), "zero residual diagonal")
        require(value(r,0) == affine(r,0), "horizontal exact affine line")
    require(errors == [F(1,8),F(3,112),F(1,160)], "exact oracles")
    require(affine(F(0),F(1,2)) == F(3,8), "sign control")
    require(value(F(0),F(1,2)) == F(2,5), "reference point outside zero line")
    try:
        value(F(0), F(-2))
    except ValueError:
        pass
    else:
        raise RuntimeError("out-of-domain input accepted")
    print("75 exact residual comparisons")
    print("attained square maxima:", *errors)
    print("sign, exact lines, and denominator domain: OK")


if __name__ == "__main__":
    main()
