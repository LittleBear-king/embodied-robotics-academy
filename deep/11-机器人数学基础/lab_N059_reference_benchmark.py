"""Reproducible offline benchmark: analytic and two independent implementations."""
import argparse
import hashlib
import json
from decimal import Decimal,localcontext
from math import log2

D=Decimal

def reference():
    with localcontext() as ctx:
        ctx.prec=65
        return D("0.5")+D("1.5")*D("-2").exp()

def step_run(n, bias=0.0):
    assert n>0
    h=1/n
    x=2.0
    for _ in range(n):
        middle=x+h*(1+bias-2*x)/2
        x+=h*(1+bias-2*middle)
    return x

def closed_discrete(n):
    with localcontext() as ctx:
        ctx.prec=65
        h=D(1)/D(n)
        z=-2*h
        return D("0.5")+D("1.5")*(1+z+z*z/2)**n

def independent_rk4(n,bias=0.0):
    assert n>0
    # Separate coordinates, independent evaluation and update.
    d=2.0-(1+bias)/2
    h=1/n
    for _ in range(n):
        a=-2*d
        b=-2*(d+h*a/2)
        c=-2*(d+h*b/2)
        e=-2*(d+h*c)
        d+=h*(a+2*b+2*c+e)/6
    return (1+bias)/2+d

def record():
    ref=float(reference())
    return {"model":"fixed-affine-decay-v1","relative_units":"seconds, normalized state",
            "initial":2.0,"terminal_seconds":1.0,"reference":str(reference()),
            "method":"explicit_midpoint","reference_decimal_digits":65,
            "rows":[{"n":n,"estimate":format(step_run(n),".17g"),
                     "abs_error":format(abs(step_run(n)-ref),".17g")}
                    for n in [8,16,32,64,128]]}

def canonical():
    return json.dumps(record(),sort_keys=True,separators=(",",":")).encode()

def run():
    ref=reference()
    assert D("0.703002924854919")<ref<D("0.703002924854920")
    assert abs(float(ref)-independent_rk4(2048))<4e-15
    print("PASS independent high-precision analytic and transformed RK4 references")
    errs=[]
    for row in record()["rows"]:
        n=row["n"]
        err=abs(step_run(n)-float(ref))
        assert abs(D.from_float(step_run(n))-closed_discrete(n))<D("5e-15")
        assert step_run(n)>float(ref)
        errs.append(err)
        print(f"n={n:3d} actual_error={err:.9g}")
    assert abs(log2(errs[-2]/errs[-1])-2)<.03
    print("PASS independent discrete oracle and fixed-endpoint refinement slope")
    a,b=independent_rk4(16),independent_rk4(32)
    assert abs(log2(abs(a-float(ref))/abs(b-float(ref)))-4)<.2
    est=(step_run(64)-step_run(128))/3
    assert abs(est-errs[-1])<.06*errs[-1] and est>0
    print("PASS reference convergence and Richardson trend against analytic truth")
    ana=float(ref)
    a,b=step_run(8192,bias=.1),independent_rk4(2048,bias=.1)
    assert abs(a-b)<1e-8 and abs(b-ana)>.04
    print("PASS agreement of two implementations cannot fix shared model drift")
    wrong_final=2.0
    for _ in range(64):
        dt=1/128 # accidentally keep half the terminal horizon
        wrong_final+=dt*(1-2*(wrong_final+dt*(1-2*wrong_final)/2))
    assert abs(wrong_final-ana)>.3
    assert abs(wrong_final-(.5+1.5*float(D(-1).exp())))<3e-5
    print("PASS terminal-time mismatch looks like model error without a run contract")
    a,b=canonical(),canonical()
    assert a==b and hashlib.sha256(a).hexdigest()==hashlib.sha256(b).hexdigest()
    print("PASS repeated canonical evidence digest",hashlib.sha256(a).hexdigest())
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--json",action="store_true")
    if parser.parse_args().json:print(canonical().decode())
    else:run()

