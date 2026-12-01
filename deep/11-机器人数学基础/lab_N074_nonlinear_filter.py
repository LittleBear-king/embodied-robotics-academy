from math import erf, exp, isclose, sqrt


def ekf(mean, var, z, r):
    jac = 2*mean
    innovation = z-mean*mean
    s = jac*jac*var+r
    k = var*jac/s
    return mean+k*innovation, (1-k*jac)**2*var+k*k*r, innovation, s


def grid(spacing, auxiliary=None):
    count = round(6/spacing)
    xs = [i*spacing for i in range(-count,count+1)]
    ws = [exp(-x*x/8 - (4-x*x)**2/(2*.25)
              - (0 if auxiliary is None else (auxiliary-x)**2/(2*.5**2))) for x in xs]
    total = sum(ws)
    mean = sum(x*w for x,w in zip(xs,ws))/total
    variance = sum((x-mean)**2*w for x,w in zip(xs,ws))/total
    region = sum(w for x,w in zip(xs,ws) if abs(x)<=.5)/total
    bands = sum(w for x,w in zip(xs,ws) if 1.5<=abs(x)<=2.5)/total
    positive = sum(w for x,w in zip(xs,ws) if x>0)/total
    maxx = max(((x,w) for x,w in zip(xs,ws) if x>0),key=lambda pair:pair[1])[0]
    return mean,variance,region,bands,positive,maxx


def main():
    assert ekf(0,4,4,.25) == (0,4,4,.25)
    assert 4**2/.25 == 64
    print("PASS zero Jacobian example ignores informative measurement and inflates innovation score")
    coarse,fine = grid(.002),grid(.001)
    assert abs(fine[0])<1e-12 and isclose(fine[4],.5,abs_tol=1e-12)
    assert abs(coarse[1]-fine[1])<1e-9 and 3.9<fine[1]<4.1
    assert abs(fine[5]-sqrt(4-.25/(2*4)))<=.00051
    print("PASS independent gridded posterior converges and matches analytic two-mode peaks")
    assert fine[2]<1e-9 and fine[3]>.999
    assert erf(.5/(2*sqrt(2)))>.19
    print("PASS nearly equal moments fail to distinguish point probability in central interval")
    plus,minus = ekf(.1,4,4,.25),ekf(-.1,4,4,.25)
    assert isclose(plus[0],-minus[0]) and isclose(plus[1],minus[1])
    assert plus[0]>7 and minus[0]<-7 and plus[1]<4
    print("PASS opposite initial expansion points produce contradictory lower-variance estimates")
    selected = grid(.001,1.9)
    assert selected[4]>.999 and 1.8<selected[0]<2.05
    print("PASS independent signed measurement, not arbitrary branch initialization, resolves ambiguity")
    sigmas,weights = (0, sqrt(8),-sqrt(8)), (.5,.25,.25)
    ez = sum(w*x*x for x,w in zip(sigmas,weights))
    exz = sum(w*x**3 for x,w in zip(sigmas,weights))
    assert isclose(ez,4) and isclose(exz,0)
    assert isclose(3*4**2-4**2+.25,32.25)
    print("PASS exact moment identity and symmetric point witness: mean recovers but linear cross gain is zero")


if __name__ == "__main__":
    main()

