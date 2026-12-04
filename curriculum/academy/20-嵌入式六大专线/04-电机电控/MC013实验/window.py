"""Synthetic mapping of an affine teaching sensor, no device access."""
from fractions import Fraction as F
def window(mode, valid_range, offset, slope):
    lo,hi=map(F,valid_range)
    b,k=map(F,(offset,slope))
    if mode not in ('unidirectional','bidirectional') or lo>=hi or not lo<=b<=hi or k<=0:
        raise ValueError("invalid mode, span or scale")
    a,c=(lo-b)/k,(hi-b)/k
    return (max(a,0),c) if mode=='unidirectional' else (a,c)
def assess(mode, valid_range, offset,slope,current):
    a,c=window(mode,valid_range,offset,slope)
    x=F(current)
    if mode=='unidirectional' and x<0: return 'outside-contract'
    return 'within-model' if a<=x<=c else 'outside-range'
if __name__=='__main__':
    for b in ('0.2','1.5','1.1'):
        for mode in ('unidirectional','bidirectional'):
            print(mode,b,window(mode,('0.2','2.8'),b,'.2'))
