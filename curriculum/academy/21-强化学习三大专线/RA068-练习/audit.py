"""Offline SAC entropy bookkeeping with finite-action analytic witnesses."""
import math

TERMINAL='terminal'
CONTINUING='continuing'
TRUNCATED='time_limit_with_final_observation'

def validate_p(p):
    if not p or not all(math.isfinite(x) and 0<=x<=1 for x in p) or abs(math.fsum(p)-1)>1e-12:
        raise ValueError("invalid probability vector")

def weight(alpha):
    if not math.isfinite(alpha) or alpha<=0:
        raise ValueError("positive finite temperature required")

def entropy(p):
    validate_p(p)
    return math.fsum(-q*math.log(q) for q in p if q)

def dot(x,y):
    if len(x)!=len(y) or not all(math.isfinite(z) for z in (*x,*y)):
        raise ValueError("dimension or nonfinite value")
    return math.fsum(a*b for a,b in zip(x,y))

def objective(p,q,alpha):
    weight(alpha)
    return dot(p,q)+alpha*entropy(p)

def gibbs(q,alpha):
    weight(alpha)
    if not q or not all(math.isfinite(v) for v in q):
        raise ValueError("finite candidate values required")
    c=max(q)
    exp=tuple(math.exp((v-c)/alpha) for v in q)
    z=math.fsum(exp)
    return tuple(v/z for v in exp), c+alpha*math.log(z)

def forward_kl(p,ref):
    validate_p(p)
    validate_p(ref)
    if len(p)!=len(ref):raise ValueError("dimension mismatch")
    if any(a>0 and b==0 for a,b in zip(p,ref)):return math.inf
    return math.fsum(a*(math.log(a)-math.log(b)) for a,b in zip(p,ref) if a)

def target(r,gamma,kind,alpha,p_next=None,q1=None,q2=None):
    if not math.isfinite(r) or not (0<=gamma<=1):raise ValueError("invalid payoff or discount")
    weight(alpha)
    if kind==TERMINAL:return r
    if kind not in (CONTINUING,TRUNCATED) or p_next is None or q1 is None or q2 is None:
        raise ValueError("cannot establish the continuation state")
    if len(p_next)!=len(q1) or len(q1)!=len(q2) or not all(math.isfinite(x) for x in (*q1,*q2)):
        raise ValueError("incompatible critic sheet")
    lower=tuple(min(a,b) for a,b in zip(q1,q2))
    return r+gamma*objective(p_next,lower,alpha)

def temperature_grads(log_alpha,h_observed,h_target):
    if not all(math.isfinite(v) for v in (log_alpha,h_observed,h_target)):raise ValueError("nonfinite")
    alpha=math.exp(log_alpha)
    weight(alpha)
    residual=h_observed-h_target
    return residual,alpha*residual

def rescale_entropy(h,scale):
    weight(scale)
    return h+math.log(scale)

def main():
    q=(0.,math.log(3));p,v=gibbs(q,1.)
    h=entropy(p)
    print(f"optimal p={p[0]:.9f},{p[1]:.9f}; value={v:.9f}; entropy={h:.9f}")
    b=(.5,.5)
    print(f"V - arbitrary-policy objective={v-objective(b,q,1):.9f}; KL witness={forward_kl(b,p):.9f}")
    print(f"wrong entropy sign penalty={objective(p,q,1)-(dot(p,q)-h):.9f}")
    for kind in (TERMINAL,CONTINUING,TRUNCATED):
        print(f"{kind}: target={target(1,.9,kind,.4,p,(4.,1.),(2.,3.)):.9f}")
    for obs in (.25,.5,.75):
        aa,bb=temperature_grads(math.log(.4),obs,.5)
        print(f"observed H={obs:.2f} direct alpha grad={aa:.6f} log-alpha chain grad={bb:.6f}")
    print(f"scale 3 shifts continuous entropy by {rescale_entropy(.25,3)-.25:.9f}")
if __name__=='__main__':main()
