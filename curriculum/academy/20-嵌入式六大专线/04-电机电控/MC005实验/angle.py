"""Exact synthetic turns; no sensing hardware or firmware."""
from fractions import Fraction as F
def electrical(mechanical, pole_pairs, sign=1, offset=F(0)):
    if type(pole_pairs) is not int or pole_pairs<=0 or sign not in (-1,1):
        raise ValueError('invalid pole pairs or orientation')
    u=sign*pole_pairs*F(mechanical)+F(offset)
    return u,u%1
def inverse_candidates(wrapped, pole_pairs, sign=1, offset=F(0)):
    electrical(0,pole_pairs,sign,offset)
    w=F(wrapped)
    if not 0<=w<1:
        raise ValueError('wrapped coordinate required')
    return tuple(sorted(((w-F(offset)+i)/(sign*pole_pairs))%1 for i in range(pole_pairs)))
if __name__=='__main__':
    print(electrical(F(3,4),4,1,F(1,8)),inverse_candidates(F(1,8),4,1,F(1,8)))
