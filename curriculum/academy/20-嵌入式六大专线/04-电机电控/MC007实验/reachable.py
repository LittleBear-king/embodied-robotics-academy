"""Synthetic steady-state scalar feasibility only. Never opens devices."""
from fractions import Fraction as F
def assess(current, resistance, emf, imax, vmax):
    i,r,e,j,u=map(F,(current,resistance,emf,imax,vmax))
    if r<=0 or j<0 or u<0: raise ValueError("invalid model")
    lower=max(-j,(-u-e)/r)
    upper=min(j,(u-e)/r)
    required=e+r*i
    reasons=tuple(x for x,failed in (('current',abs(i)>j),('voltage',abs(required)>u)) if failed)
    return {'range': (lower,upper) if lower<=upper else None,
            'required_voltage': required,'reasons':reasons}
if __name__=='__main__':
    for i,e in [(2,2),(2,5),(4,2),(4,5)]:
        print(i,e,assess(i,1,e,3,6))
