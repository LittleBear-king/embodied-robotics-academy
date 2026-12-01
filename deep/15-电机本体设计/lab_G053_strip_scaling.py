"""Dimensionless isolated-strip eddy-loss analogy; not real magnets."""
from fractions import Fraction as F

def density_moment(width, n):
    dx=width/n
    # Composite Simpson, independent integral of the E^2 profile.
    assert n%2==0 and n>=2
    return dx/3*sum((1 if j in (0,n) else 4 if j%2 else 2)*
                    (-width/2+j*dx)**2 for j in range(n+1))

def ratio(widths, n):
    assert widths and min(widths)>0
    w=sum(widths)
    return sum(density_moment(b,n) for b in widths)/density_moment(w,n)

def main():
    for k in (1,2,3,4,8):
        sizes=[F(1,k)]*k
        for n in (4,16,64):
            a=ratio(sizes,n)
            assert a==sum(b**3 for b in sizes)/(sum(sizes)**3)==F(1,k*k)
        print(k,'equal isolated strips, normalized loss proxy',a)
    uneq=[F(1,4),F(3,4)]
    assert ratio(uneq,64)==F(7,16)>F(1,4)
    coarse=ratio([F(1,4)]*4,16)
    eta=F(1,5)
    toy_residual=eta+(1-eta)*coarse
    assert toy_residual==F(1,4)>coarse
    # Same spectral amplitudes but higher frequency means stronger local forcing.
    amps={1:F(1),3:F(1,10)}
    freq_weight=sum((m*b)**2/2 for m,b in amps.items())
    assert freq_weight==F(109,200)
    print('PASS: integral vs cubics, unequal widths, residual contrast, frequency term')
    print('Synthetic scaling only, no actual magnet, cut pattern, mounting or approval.')

if __name__=='__main__':
    main()
