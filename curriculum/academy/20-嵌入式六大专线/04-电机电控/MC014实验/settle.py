"""Pure, synthetic lumped RC acquisition bound; no real sampling or I/O."""
from math import exp, log, isfinite
def assess(resistance, capacitance, seconds, span, bits, step):
    values=(resistance,capacitance,seconds,span,step)
    if not all(map(isfinite,values)) or min(resistance,capacitance,span)<=0 or seconds<0 or type(bits) is not int or not 1<=bits<=24 or step<0:
        raise ValueError("invalid synthetic contract")
    tau=resistance*capacitance
    half=span/(2**(bits+1))
    err=step*exp(-seconds/tau)
    min_time=0 if step<=half else tau*log(step/half)
    return err,half,min_time,seconds>=min_time
if __name__=='__main__':
    print(assess(1000,1e-9,4e-6,2,8,1))
