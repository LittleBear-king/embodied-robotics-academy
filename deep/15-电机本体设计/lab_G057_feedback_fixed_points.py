"""Toy monotone feedback roots, never an operating range for real materials."""
A=.4
ALPHA=.2
GAMMA=.1
DOMAIN=4.0

def copper(theta, current):
    return A*current**2*(1+ALPHA*theta)

def fixed_i(theta):
    return copper(theta,1.0)

def proxy_torque_fixed(theta):
    b=1-GAMMA*theta
    assert b>0 and 0<=theta<=DOMAIN
    return copper(theta,1/b)

def resid(theta, heat, loss):
    return heat(theta)-loss*theta

def bracket(heat, loss):
    lo,hi=0.0, DOMAIN
    if not (resid(lo,heat,loss)>0>resid(hi,heat,loss)):
        raise ValueError('not bracketed on declared interval')
    for _ in range(75):
        m=(lo+hi)/2
        if resid(m,heat,loss)>0:
            lo=m
        else:
            hi=m
    return (lo+hi)/2

def advance(heat, loss, theta):
    # Manufactured unit capacity, small step; reference not used while advancing.
    for _ in range(12000):
        theta+=.01*resid(theta,heat,loss)
        if not 0<=theta<=DOMAIN:
            raise ValueError('left declared interval, no extrapolation')
    return theta

def main():
    loss=1.0
    iroot=bracket(fixed_i,loss)
    troot=bracket(proxy_torque_fixed,loss)
    assert abs(iroot-A/(loss-A*ALPHA))<1e-12
    assert .43<iroot<.44 and .48<troot<.49 and troot>iroot
    # Independent cubic from multiplying through by (1-gamma*y)^2.
    assert abs(troot*(1-GAMMA*troot)**2-A*(1+ALPHA*troot))<1e-12
    for f,r in [(fixed_i,iroot),(proxy_torque_fixed,troot)]:
        for initial in (0,.8):
            assert abs(advance(f,loss,initial)-r)<1e-10
        slope=(f(r+1e-5)-f(r-1e-5))/2e-5-loss
        assert slope<0
    try:
        bracket(fixed_i, .05)
    except ValueError:
        pass
    else:
        raise AssertionError('no-root branch not caught')
    print('PASS: fixed-current analytic root, torque-proxy cubic, dynamics and invalid bracket')
    print('Synthetic roots',round(iroot,8),round(troot,8))
    print('No real temperature, load, material or certification.')

if __name__=='__main__':
    main()
