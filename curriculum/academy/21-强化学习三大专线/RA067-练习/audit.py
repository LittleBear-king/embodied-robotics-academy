"""Offline probability bookkeeping for an ideal squashed Gaussian."""
import math

LOG2=math.log(2.0)
HALF_LOG_2PI=.5*math.log(2*math.pi)

def validate(*values):
    if not all(math.isfinite(x) for x in values):
        raise ValueError("finite scalars required")

def log_jacobian(u):
    validate(u)
    a=abs(u)
    return 2*(LOG2-a-math.log1p(math.exp(-2*a)))

def log_prior(u,mu,sigma):
    validate(u,mu,sigma)
    if sigma<=0:raise ValueError("sigma must be positive")
    return -.5*((u-mu)/sigma)**2-math.log(sigma)-HALF_LOG_2PI

def log_from_latent(u,mu,sigma,scale=1.0):
    validate(scale)
    if scale<=0:raise ValueError("positive scale required")
    return log_prior(u,mu,sigma)-log_jacobian(u)-math.log(scale)

def log_from_action(action,mu,sigma,bias=0.0,scale=1.0):
    validate(action,bias,scale)
    if scale<=0:raise ValueError("positive scale required")
    y=(action-bias)/scale
    if not -1<y<1:raise ValueError("outside open support; need provenance, not silent clamp")
    return log_from_latent(math.atanh(y),mu,sigma,scale)

def cdf(z,mu,sigma):
    return math.erfc(-(z-mu)/(math.sqrt(2.0)*sigma))/2

def cdf_action(a,mu,sigma,bias,scale):
    y=(a-bias)/scale
    if y<=-1:return 0.
    if y>=1:return 1.
    return cdf(math.atanh(y),mu,sigma)

def simpson(f,left,right,steps=1000):
    if steps<2 or steps%2:raise ValueError("need positive even subintervals")
    h=(right-left)/steps
    return h*(f(left)+f(right)+math.fsum((4 if i%2 else 2)*f(left+i*h) for i in range(1,steps)))/3

def mass_report():
    mu,sigma,bias,scale=.35,.8,1.,3.
    cuts=(-1.7,-.8,.4,1.5,2.7,3.7)
    return [(cdf_action(b,mu,sigma,bias,scale)-cdf_action(a,mu,sigma,bias,scale),
             simpson(lambda v:math.exp(log_from_action(v,mu,sigma,bias,scale)),a,b))
             for a,b in zip(cuts,cuts[1:])]

def main():
    for i,(direct,quad) in enumerate(mass_report(),1):
        print(f"asymmetric physical bin {i}: cdf={direct:.9f} quad={quad:.9f}")
    good=simpson(lambda y: math.exp(log_from_action(y,0,1)),-.9,.9)
    bad=simpson(lambda y:math.exp(log_prior(math.atanh(y),0,1)),-.9,.9)
    print(f"mass on [-.9,.9]: proper={good:.9f} missing_jac={bad:.9f}")
    for u in (0.,5.,20.,30.):
        print(f"u={u:.0f}: rounded_boundary={abs(math.tanh(u))==1} log_jac={log_jacobian(u):.9f}")
    print(f"normalized log-density - physical log-density for scale 3: {log_from_latent(.35,.4,.9) - log_from_latent(.35,.4,.9,3.):.9f}")
    print(f"clip +.8 point-mass: {1-cdf(math.atanh(.8),0,1):.9f}")
if __name__=='__main__':main()
