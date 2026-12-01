from fractions import Fraction as Q
from math import sqrt


CASES = {
    "nominal": (0, (0,)*8, (0,1,-1,1,0,0,-1,0)),
    "outlier": (0, (0,)*8, (0,0,0,30,0,0,0,0)),
    "real_jump": (0, (0,0,0,4,4,4,4,4), (0,0,0,4,4,4,4,4)),
    "gap": (3, (3,)*8, (3,3,3,None,None,None,3,3)),
}
METHODS = {
    "normal": (Q(1), Q(1,4), None, False),
    "robust": (Q(1), Q(1,4), Q(2), False),
    "over_robust": (Q(1), Q(1,4), Q(1,10), False),
    "tight": (Q(1,100), Q(0), None, False),
    "false_zero": (Q(1), Q(1,4), None, True),
}


def replay(case, method):
    start, _, observations = case
    p, process_var, cap, fill = method
    x = Q(start)
    history = []
    for z in observations:
        p0 = p + process_var
        old = x
        raw = None if z is None else Q(z)-old
        if z is None and not fill:
            p = p0
            used, clipped = False, False
        else:
            e = (Q(0)-old) if z is None else raw
            k = p0/(p0+1)
            limit = e if cap is None else min(cap, max(-cap,e))
            x = old+k*limit
            p = (1-k)*p0  # Gaussian recursion proxy; not a clipped posterior variance.
            used, clipped = True, limit != e
        history.append((x,p,used,raw,clipped))
    return history


def measures(truth, history):
    errors = [abs(x-y) for y,(x,*_) in zip(truth,history)]
    return sum(errors)/len(errors), max(errors)


def main():
    nominal = CASES["nominal"]
    first = replay((0,(0,),(1,)),METHODS["normal"])[0]
    assert first == (Q(5,9),Q(5,9),True,Q(1),False)
    assert len(nominal[1]) == 8 and len(nominal[2]) == 8
    print("PASS independent single observation calculation and shared fixture shape")
    out = {name: replay(CASES["outlier"],v) for name,v in METHODS.items()}
    assert out["normal"][3][0]>10 and 0<out["over_robust"][3][0]<out["robust"][3][0]<1
    assert all(out[name][3][4] for name in ("robust","over_robust"))
    print("PASS clipping limits damage from a single known transport spike")
    jump = {name: replay(CASES["real_jump"],v) for name,v in METHODS.items()}
    assert jump["normal"][-1][0]>Q(7,2)>jump["over_robust"][-1][0]
    assert measures(CASES["real_jump"][1],jump["normal"])[0] < measures(CASES["real_jump"][1],jump["over_robust"])[0]
    print("PASS excessive clipping masks sustained true movement")
    assert jump["tight"][-1][1] < jump["normal"][-1][1]
    assert abs(4-jump["tight"][-1][0]) > abs(4-jump["normal"][-1][0])
    print("PASS overconfident model variance and reference error can move in opposite directions")
    gap = CASES["gap"]
    clean, bad = replay(gap,METHODS["normal"]), replay(gap,METHODS["false_zero"])
    assert all(clean[i][0]==3 and not clean[i][2] and clean[i][3] is None for i in range(3,6))
    assert clean[5][1]-clean[2][1]==Q(3,4)
    assert bad[5][0]<Q(3,2) and bad[5][1]<clean[5][1]
    print("PASS legal absence freezes correction, while fake zero creates confident error")
    for label, case in CASES.items():
        print(label)
        for method, cfg in METHODS.items():
            rows = replay(case,cfg)
            mae,worst = measures(case[1],rows)
            # This is a descriptive fraction, not a calibrated 95% coverage estimate.
            fraction_inside = sum(abs(float(r[0]-y)) <= 2*sqrt(float(r[1]))
                                  for y,r in zip(case[1],rows))/len(rows)
            print(f"  {method:12} mae={float(mae):.3f} peak={float(worst):.3f}"
                  f" inside2s={fraction_inside:.2f}"
                  f" used={sum(r[2] for r in rows)} clipped={sum(r[4] for r in rows)}")
    assert all(row[3] is None for row in clean[3:6])
    assert any(row[3]==0 for row in clean[:3])
    print("PASS report separates error, uncertainty proxy, used, clipped, and valid zero innovation")


if __name__ == "__main__":
    main()

