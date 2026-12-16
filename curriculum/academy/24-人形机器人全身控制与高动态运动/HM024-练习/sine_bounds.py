from fractions import Fraction as F
from math import factorial


def need(ok, label):
    if not ok:
        raise ValueError(label)


def partial(x,n):
    return sum(((-1)**k*x**(2*k+1)/factorial(2*k+1) for k in range(n)), F(0))


def wide(x):
    need(type(x) is F and abs(x) <= 1, "explicit fraction within paper interval")
    return tuple(sorted((x, x-x**3/6)))


def narrow(x):
    return tuple(sorted((partial(x,6),partial(x,7))))


def main():
    count = 0
    for k in range(-24,25):
        x = F(k,24)
        low,hi = wide(x)
        a,b = narrow(x)
        need(low <= a <= b <= hi, "nested exact certificates")
        p,q = narrow(-x)
        need((a,b) == (-q,-p), "odd reflection")
        need(hi-low == abs(x)**3/6, "cubic width")
        count += 1
    x = F(1,2)
    need(wide(x) == (F(23,48),F(1,2)), "fixed rational oracle")
    need(wide(F(1,4)) == (F(95,384),F(1,4)), "halved angle oracle")
    need(wide(F(0)) == (0,0), "zero boundary")
    for v in (F(5,4), 1):
        try:
            wide(v)
        except ValueError:
            continue
        raise RuntimeError("bad input accepted")
    print("certified rational points:", count)
    print("half and quarter interval widths:",F(1,48),F(1,384))
    print("nested intervals, odd reflection, zero, and invalid input: OK")


if __name__ == "__main__":
    main()
