from cmath import exp
from math import cos, pi, sin, sqrt

ORDERS = (1, 3, 5, 7)
BETA = pi / 6
STARTS = ((0,1), (12,1), (1,1), (13,1), (6,-1), (7,-1), (18,-1), (19,-1))


def factors(n, span):
    # This factorization is specific to the symmetric two-coil belt model.
    pitch = sin(n*span*BETA/2)
    distribution = cos(n*BETA/2)
    return pitch,distribution,pitch*distribution


def direct(n, span, offset=0):
    # 24 mechanical slots; n is electrical order, i.e., mechanical order 2*n.
    acc = 0j
    for start, sign in STARTS:
        left = (start+offset)%24
        right = (start+offset+span)%24
        acc += sign*(exp(1j*n*left*BETA)-exp(1j*n*right*BETA))
    return acc/(2*len(STARTS))


def report():
    print("y  n      Kp         Kd         Kw       |W_A-W_B|")
    for y in (6,5,4):
        for n in ORDERS:
            kp,kd,kw = factors(n,y)
            print(f"{y}  {n}  {kp:+.6f}  {kd:+.6f}  {kw:+.6f}     {abs(direct(n,y)-direct(n,y,4)):.6f}")
    print("imbalanced third (toy voltage ratio) = "
          f"{abs(direct(3,5)-0.97*direct(3,5,4)):.6f}")


def test():
    full = (cos(pi/12),-sqrt(2)/2,cos(5*pi/12),cos(5*pi/12))
    short = ((2+sqrt(3))/4,-0.5,(2-sqrt(3))/4,-(2-sqrt(3))/4)
    for y, expected in ((6,full),(5,short)):
        for n, target in zip(ORDERS, expected):
            kp,kd,kw = factors(n,y)
            a,b,c = [direct(n,y,d) for d in (0,4,8)]
            axis = -1j * exp(1j*n*(y+1)*BETA/2)
            la = a-b
            assert abs(kw-target)<1e-12
            assert abs(a/axis-kw)<1e-12
            assert abs(b-a*exp(1j*n*2*pi/3))<1e-12
            assert abs(c-a*exp(1j*n*4*pi/3))<1e-12
            assert abs(abs(la)-abs(a)*(0 if n%3==0 else sqrt(3)))<1e-12
    assert abs(direct(3,4))<1e-12 and abs(direct(1,4))>0.8
    assert abs(direct(2,5))<1e-12 and abs(direct(4,5))<1e-12
    assert abs(direct(1,5,1)-direct(1,5)*exp(1j*BETA))<1e-12
    assert abs(direct(7,5,1)-direct(7,5)*exp(7j*BETA))<1e-12
    assert abs(direct(3,5)-direct(3,5,4))<1e-12
    assert abs(direct(3,5)-0.97*direct(3,5,4))>0.0149
    assert (direct(5,5,4)/direct(5,5)).imag<0
    assert (direct(7,5,4)/direct(7,5)).imag>0
    print("PASS | analytic factors, direct slots, phase and line, rotation, zero and imbalance")


if __name__ == "__main__":
    test()
    report()
