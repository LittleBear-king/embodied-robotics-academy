from fractions import Fraction as F
from itertools import product


def run(r, z, zhat, d, dhat, c, chat, cap=None):
    if cap is not None and cap < 0:
        raise ValueError('invalid cap')
    request = r-dhat-chat*zhat
    adopted = request if cap is None else max(-cap,min(cap,request))
    out = adopted+d+c*z
    return request,adopted,out,out-r


def check(actual, want):
    if actual != want:
        raise AssertionError((actual,want))


if __name__ == '__main__':
    check(run(4,2,2,1,1,F(1,2),F(1,2)), (2,2,4,0))
    check(run(4,2,2,1,1,F(1,2),0), (3,3,5,1))
    check(run(4,2,2,1,1,F(1,2),-F(1,2)), (4,4,6,2))
    check(run(4,2,0,1,1,F(1,2),F(1,2)), (3,3,5,1))
    check(run(4,2,2,1,1,F(1,2),F(1,2),1), (2,1,3,-1))
    check(run(4,2,2,1,2,F(1,2),0), (2,2,4,0))
    try:
        run(4,2,2,1,1,1,1,-1)
    except ValueError:
        pass
    else:
        raise AssertionError('negative cap')
    n = 0
    for r,z,zhat,d,dhat,c,chat,cap in product(
        range(-2,3),range(-2,3),range(-2,3),range(-1,2),range(-1,2),
        (F(-1,2),0,F(1,2)),(F(-1,2),0,F(1,2)),(None,0,1,2)):
        req,act,y,res = run(r,z,zhat,d,dhat,c,chat,cap)
        # Compute the signed ledger without reevaluating output.
        check(res,(d-dhat)+(c-chat)*z+chat*(z-zhat)+(act-req))
        if cap is not None:
            check(abs(act) <= cap,True)
            check((act-req)*(req+act) <= 0,True)
        n += 1
    print('fixed residuals: 0, +1, +2, +1, -1, 0')
    print('signed balance comparisons:',n)
