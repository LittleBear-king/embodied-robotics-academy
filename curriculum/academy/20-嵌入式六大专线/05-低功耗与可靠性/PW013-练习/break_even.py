"""Synthetic exact time and energy budget; never changes a system power mode."""
from fractions import Fraction as F
def plan(idle,shallow,deep,enter_t,exit_t,enter_e,exit_e,deadline):
    values=(idle,shallow,deep,enter_t,exit_t,enter_e,exit_e,deadline)
    if any(type(v) is not int or v<0 for v in values) or idle==0: raise ValueError("invalid synthetic inputs")
    baseline=shallow*idle
    transitions=enter_t+exit_t
    if transitions>idle or exit_t>deadline:
        return "UNAVAILABLE",baseline,None
    candidate=enter_e+exit_e+deep*(idle-transitions)
    return ("SAVE" if candidate<baseline else "TIE" if candidate==baseline else "LOSS"),baseline,candidate
if __name__=="__main__":
    def row(t,d=3):
        return plan(t,4,1,2,3,16,19,d)
    assert F(16+19-1*(2+3),4-1)==10
    assert row(7)==("LOSS",28,37)
    assert row(10)==("TIE",40,40)
    assert row(25)==("SAVE",100,55)
    assert row(25,2)==("UNAVAILABLE",100,None)
    assert row(4)==("UNAVAILABLE",16,None)
    assert plan(25,1,1,2,3,16,19,3)==("LOSS",25,55)
    for args in [(0,4,1,2,3,16,19,3),(3,4,1,2,3,-1,19,3),(9,4,1,True,3,16,19,3)]:
        try: plan(*args)
        except ValueError: pass
        else: raise AssertionError("invalid observations")
    print(row(7),row(10),row(25),row(25,2))
