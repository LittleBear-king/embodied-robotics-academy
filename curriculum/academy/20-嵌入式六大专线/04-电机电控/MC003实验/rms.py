"""Fabricated waveform arithmetic, no drivers or physical I/O."""
from math import sqrt,isfinite

def waveform(values, weights=None):
    values=list(values)
    weights=[1]*len(values) if weights is None else list(weights)
    if not values or len(values)!=len(weights) or any(not isfinite(w) or w<=0 for w in weights) or any(not isfinite(x) for x in values):
        raise ValueError("invalid samples")
    s=sum(weights)
    return max(map(abs,values)),sqrt(sum(w*x*x for w,x in zip(weights,values))/s)

def balanced(source, connection, quantity):
    if not isfinite(source) or source<0 or connection not in {'Y','delta'} or quantity not in {'phase-rms','phase-peak','line-rms','line-peak'}:
        raise ValueError("ambiguous or illegal input")
    rms=source/sqrt(2) if quantity.endswith('peak') else source
    ratio=sqrt(3) if connection=='delta' else 1
    prms=rms/ratio if quantity.startswith('line') else rms
    return prms,prms*ratio,prms*sqrt(2)

if __name__=='__main__':
    print(waveform([0,2,0,-2]))
    print(balanced(6,'delta','line-rms'))
