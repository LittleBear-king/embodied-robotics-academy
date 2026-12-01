from dataclasses import dataclass
from math import isclose


LOW,HIGH=0.0,1.25
DERIV_TOL=1e-8
SCORE_TOL=1e-6
TRAIN_TOL=0.01
HOLDOUT_TOL=0.01


@dataclass(frozen=True)
class Result:
    status:str
    publish:object
    audit:tuple


def feasible(x):
    return LOW<=x<=HIGH


def train(x, z):
    return (x*x-z)**2/2


def certified_residual(x,z):
    g=2*x*(x*x-z)
    # At the interval ends only the inward directional derivative matters.
    if x==LOW:
        return max(0,-g)
    if x==HIGH:
        return max(0,g)
    return abs(g)


def run(z, validation_read, x=.1, mode="damped", budget=80, wrong=False):
    audit=[]
    def reject(why):
        return Result(why,None,tuple(audit))
    if not feasible(x):
        return reject("invalid_initial")
    for i in range(budget+1):
        eps=1e-5
        fd=((x+eps)**2-(x-eps)**2)/(2*eps)
        j=(-2 if wrong else 2)*x
        if not isclose(j,fd,abs_tol=DERIV_TOL):
            audit.append(("derivative",i,x,j,fd))
            return reject("derivative_mismatch")
        g=j*(x*x-z)
        if certified_residual(x,z)<=SCORE_TOL:
            h=abs(2*x-validation_read)
            t=train(x,z)
            audit.append(("gate",i,x,t,h))
            if t>TRAIN_TOL or h>HOLDOUT_TOL:
                return reject("external_rejection" if x in (LOW,HIGH) else "holdout_rejection")
            return Result("accepted",x,tuple(audit))
        if i==budget:
            return reject("budget")
        p=-g/(j*j+(1 if mode=="damped" else 0))
        trial=x+p
        if not feasible(trial):
            audit.append(("infeasible_proposal",i,trial))
            if mode=="bare":
                return reject("infeasible_trial")
            trial=min(HIGH,max(LOW,trial))
        if not feasible(trial) or train(trial,z)>=train(x,z):
            return reject("no_decrease")
        audit.append(("accepted_internal",i,trial))
        x=trial
    raise AssertionError("unreachable")


def main():
    best=run(1,2)
    assert best.status=="accepted" and abs(best.publish-1)<1e-6
    assert train(best.publish,1)<1e-10
    # Independent analytic optimum: square residual zero occurs at +/-1;
    # the nonnegative domain permits only +1.
    assert feasible(1) and train(1,1)==0
    print("PASS preregistered positive control and independent analytic optimum")
    bare=run(1,2,mode="bare")
    assert bare.status=="infeasible_trial" and bare.publish is None
    assert isclose(bare.audit[0][2],101/20)
    print("PASS bare Gauss-Newton infeasible step is not a published candidate")
    mismatch=run(1,2,wrong=True)
    assert mismatch.status=="derivative_mismatch" and mismatch.publish is None
    assert isclose(mismatch.audit[0][3],-.2) and isclose(mismatch.audit[0][4],.2)
    print("PASS predeclared derivative check catches sign corruption")
    shifted=run(4,4)
    assert shifted.status=="external_rejection" and shifted.publish is None
    assert shifted.audit[-1][2]==HIGH and certified_residual(HIGH,4)==0
    assert shifted.audit[-1][4]==1.5
    print("PASS constrained optimum is real but not an acceptable calibration")
    wrong_holdout=run(1,2.6)
    assert wrong_holdout.status=="holdout_rejection" and wrong_holdout.publish is None
    assert wrong_holdout.audit[-1][3]<1e-10
    print("PASS tiny training residual cannot override independent holdout")
    for out,why in ((run(1,2,x=0),"external_rejection"),(run(1,2,budget=1),"budget"),
                    (run(1,2,x=-1),"invalid_initial")):
        assert out.status==why and out.publish is None
    print("PASS zero gradient, finite budget, and invalid start fail without publication")


if __name__=="__main__":
    main()

