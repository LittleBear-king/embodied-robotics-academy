from fractions import Fraction

HALF = Fraction(1,2)


def check(x, h):
    if type(x) is not Fraction or type(h) is not Fraction or h <= 0:
        raise ValueError("exact classroom ink fraction only")


def arithmetic(x, h):
    check(x,h)
    t = x/h
    n,r = divmod(t.numerator, t.denominator)
    return h*(n + (2*r > t.denominator or (2*r == t.denominator and n%2 == 1)))


def geometry(x,h):
    check(x,h)
    t = x/h
    bound = abs(t.numerator)//t.denominator+2
    winner = min(range(-bound,bound+1), key=lambda j: (abs(x-j*h), j%2))
    return h*winner


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    cases = [
        (Fraction(1,2), Fraction(0), Fraction(0)),
        (Fraction(-3,2), Fraction(-2), Fraction(-2)),
        (Fraction(5,8), Fraction(1), Fraction(0)),
        (Fraction(11,8), Fraction(1), Fraction(2)),
        (Fraction(-5,8), Fraction(-1), Fraction(0)),
    ]
    for x, direct, twice in cases:
        require(arithmetic(x,Fraction(1)) == direct, "worked direct")
        require(arithmetic(arithmetic(x,HALF),Fraction(1)) == twice, "worked twice")
    mismatches = 0
    for n in range(-64,65):
        x = Fraction(n,16)
        for h in (Fraction(1), HALF, Fraction(1,4)):
            a = arithmetic(x,h)
            require(a == geometry(x,h), "independent")
            require(abs(a-x) <= h/2 and arithmetic(a,h) == a, "bound and fixed grid")
            require(arithmetic(-x,h) == -a, "reflection")
        a,b = arithmetic(x,Fraction(1)), arithmetic(arithmetic(x,HALF),Fraction(1))
        require(abs(b-x) <= Fraction(3,4), "triangle bound")
        mismatches += a != b
    for x,h in [(0, HALF), (HALF, Fraction(0)), (HALF, Fraction(-1)), (0.5, HALF)]:
        for f in (arithmetic,geometry):
            try:
                f(x,h)
            except ValueError:
                pass
            else:
                raise RuntimeError("rejected type or grid")
    require(mismatches == 24, "finite mismatch count")
    print("PSE071 fictional inputs=129 grid comparisons=387")
    print(f"double-rounding contrasts={mismatches} worked=5 malformed=4")


if __name__ == "__main__":
    main()
