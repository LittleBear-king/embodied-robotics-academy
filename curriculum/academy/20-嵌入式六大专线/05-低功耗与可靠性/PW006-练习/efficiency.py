"""Pure synthetic settled load points; efficiency numbers are exact fractions."""
from fractions import Fraction as F
POINTS={"light":(F(2),F(1,2)), "busy":(F(40),F(4,5))}
def energy(segments):
    in_sum=out_sum=0
    if not segments: raise ValueError("empty trace")
    for kind,t_ms in segments:
        if kind not in POINTS or type(t_ms) is not int or t_ms<=0:
            raise ValueError("unknown point or bad duration")
        out_mw,eta=POINTS[kind]
        out_sum+=out_mw*t_ms
        in_sum+=out_mw*t_ms/eta
    return out_sum,in_sum,out_sum/in_sum
if __name__=="__main__":
    out,inp,ratio=energy([("light",90),("busy",10)])
    assert (out,inp,ratio)==(580,860,F(29,43))
    assert out/F(4,5)==725 != inp
    assert ratio != (F(1,2)*90+F(4,5)*10)/100
    assert energy([("busy",10)])[2]==F(4,5)
    assert energy([("light",40),("light",50),("busy",10)])==(out,inp,ratio)
    for rows in ([],[("idle",10)],[("light",0)],[("busy",True)]):
        try: energy(rows)
        except ValueError: pass
        else: raise AssertionError("invalid/untested point accepted")
    print(out,inp,ratio)
