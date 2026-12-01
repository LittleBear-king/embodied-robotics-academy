"""Synthetic axial manufactured integrals only, no dimensional ratings."""
from fractions import Fraction as F

cases={
    'fit_balanced': {'torque': F(3,25),'flux':F(3,25),'leakage':F(-1,5)},
    'holdout_end_dominant': {'torque':F(1,4),'flux':F(1,10),'leakage':F(-1,2)},
    'holdout_signed': {'torque':F(-1,10),'flux':F(3,25),'leakage':F(-1,20)},
}
base={'torque':F(100),'flux':F(5),'leakage':F(0)}
# For nonzero base, the end-shaped quadratic integrates to correction d;
# the odd term is independent scale and cancels only in the total.
def sample(x,y0,d):
    return y0+(y0 or 1)*3*d*x*x+F(1,7)*x

def integrate_simpson(y0,d):
    n=128
    h=F(2,n)
    return h/6*sum((1 if j in (0,n) else 4 if j%2 else 2)*
                   sample(-1+j*h,y0,d) for j in range(n+1))

def main():
    ref={}
    for name,cs in cases.items():
        ref[name]={}
        for k,y0 in base.items():
            d=cs[k]
            ref[name][k]=integrate_simpson(y0,d)
            assert ref[name][k]==y0+(y0 or 1)*d
    a=ref['fit_balanced']['torque']/base['torque']
    tol=F(1,25)
    hits=[]
    for name, row in ref.items():
        metrics={}
        for k, v in row.items():
            if not base[k]:
                assert v
                metrics[k]='undefined ratio; use absolute difference'
                continue
            err=(a*base[k]-v)/abs(base[k])
            metrics[k]=str(err)
            if abs(err)<=tol: hits.append((name,k))
        print(name,metrics)
    assert hits==[('fit_balanced','torque'),('fit_balanced','flux'),('holdout_end_dominant','flux'),('holdout_signed','flux')]
    assert sample(F(1),F(0),F(-1,20))!=sample(F(-1),F(0),F(-1,20))
    print('PASS: independent exact Simpson vs moments, shared-factor holdout failure, zero denominator')
    print('synthetic teaching data only; no machine or approval')

if __name__=='__main__':
    main()
