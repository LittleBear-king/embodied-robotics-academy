"""Two normalized load variables in an invented paper constraint model."""
from fractions import Fraction as F

# Toy data, all dimensionless; none are physical/material operating limits.
MAG = F("1.1")
ELEC = F("1.2")
TEMP_PROXY = F("1.3")
COEFF = F("0.35")
KNEE = F("1.25")
ARM = F("0.45")
EFF = F("0.82")


def classify(b, a, saturation=True):
    if b < 0 or a < 0:
        raise ValueError("use non-negative magnitudes in this toy quadrant")
    margins = {"magnetic": MAG-b, "electric": ELEC-a,
               "thermal": TEMP_PROXY - a*a - COEFF*b*b}
    if saturation:
        margins["toy knee"] = KNEE - b - ARM*a
    return tuple(k for k,v in margins.items() if v<0), tuple(k for k,v in margins.items() if v==0)


def objective(b,a,k=EFF):
    if b<0 or a<0 or not 0<=k<=1:
        raise ValueError("invalid toy quantity")
    return k*b*a


def sweep(step=F(".05"), saturation=True):
    n = int(F("1.4")/step)
    ok = [(objective(b,a),b,a)
          for i in range(n+1) for j in range(n+1)
          if not classify(b:=i*step,a:=j*step,saturation)[0]]
    return len(ok),max(ok)


def diagram():
    step = F(".10")
    print("map: columns b=0.0..1.4, rows a=1.4..0.0; . feasible, K knee, T thermal, M/E cap")
    for j in range(14,-1,-1):
        row = []
        for i in range(15):
            violated, active = classify(i*step,j*step)
            names = violated or active
            row.append("." if not names else {"toy knee":"K","thermal":"T",
                "magnetic":"M","electric":"E"}[names[0]] if len(names)==1 else "#")
        print(f"{float(j*step):.1f}", "".join(row))


def verify():
    assert classify(F(".8"),F("1")) == ((),("toy knee",))
    assert classify(F(".8"),F("1.01"))[0] == ("toy knee",)
    assert classify(F(".4"),F("1.15"))[0] == ("thermal",)
    assert classify(F("1.15"),F(".2"))[0] == ("magnetic",)
    assert classify(F("0"),F("1.25"))[0] == ("electric","thermal")
    delta=F(".03")
    assert objective(F(".8")+delta,1)>objective(F(".8"),1)
    assert classify(F(".8")+delta,F(1))[0] == ("toy knee",)
    assert objective(F(".8"),1,F(".41"))*2 == objective(F(".8"),1)
    assert sweep() == (460,(F(".656"),F(".8"),F(1)))
    assert sweep(saturation=False) == (505,(F(".81795"),F("1.05"),F(".95")))
    try:
        classify(F("-1"),F(0))
    except ValueError:
        pass
    else:
        raise AssertionError("negative normalized magnitude accepted")


if __name__ == "__main__":
    verify()
    print("PASS: constraints, exact knee, objective and completed grid independent fixtures")
    for step in (F(".05"),F(".025"),F(".0125")):
        for use in (True,False):
            count,(score,b,a) = sweep(step,use)
            print(float(step), "knee on" if use else "knee omitted (diagnostic)", count,
                  float(score), float(b), float(a), classify(b,a)[0])
    diagram()
    print("TEACHING ONLY: invented variables and knee, no material or product rating.")
