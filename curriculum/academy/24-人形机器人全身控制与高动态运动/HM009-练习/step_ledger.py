"""Scalar paper recurrence, no contact solver, device, or model execution."""
from fractions import Fraction as F
from math import exp

CASES = ((F(1),F(1,2)),(F(3),F(1,2)),(F(4),F(1,2)),
         (F(5),F(1,2)),(F(5),F(1,5)))
EXPECTED = ("positive_decay","alternating_decay","neutral_flip","amplifying","one_step_zero")


def need(ok, label):
    if not ok:
        raise RuntimeError(label)


def repeat(rate, step, count):
    x = F(1)
    out = [x]
    for _ in range(count):
        x -= step * rate * x
        out.append(x)
    return tuple(out)


def power(rate, step, count):
    q = 1-rate*step
    return tuple(q**j for j in range(count+1))


def classify(q):
    if q == 0:
        return "one_step_zero"
    if q == -1:
        return "neutral_flip"
    if abs(q) > 1:
        return "amplifying"
    return "positive_decay" if q > 0 else "alternating_decay"


def main():
    for (rate,step), expected in zip(CASES,EXPECTED,strict=True):
        values = repeat(rate,step,4)
        q = 1-rate*step
        need(values==power(rate,step,4) and classify(q)==expected,"paper power")
        print(f"rate={rate} step={step} q={q} result={expected} values="+",".join(map(str,values)))
    errors = []
    for n in (4,8,16):
        target = exp(-1.0)
        step = F(1,n)
        vals = repeat(F(1),step,n)
        need(vals==power(F(1),step,n),"fixed horizon")
        errors.append(abs(float(vals[-1])-target))
    need(errors[0]>errors[1]>errors[2]>0,"fixed horizon refinement")
    need(repeat(*CASES[0],4)==repeat(F(2),F(1,4),4),"same product")
    print("checks=iterated_vs_power,fixed_horizon_exp_refinement,same_product_not_same_extent")


if __name__ == "__main__":
    main()
