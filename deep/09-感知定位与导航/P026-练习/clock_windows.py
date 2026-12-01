"""Synthetic paired event timestamps; a constant offset versus affine skew."""
from dataclasses import dataclass
from math import sin, sqrt, tau, isfinite
from statistics import fmean
import json, argparse

OFFSET = .071
SKEW = 165e-6


@dataclass(frozen=True)
class Event:
    tag: str
    a: float
    b: float
    arrival_b: float


def records(ticks, prefix):
    output=[]
    for j,t in enumerate(ticks):
        capture_jitter=.00047*sin(tau*.743*t+.2)+.00018*sin(2.19*j)
        b=t+OFFSET+SKEW*t+capture_jitter
        delivery=.003 + .0012*(1+sin(1.33*j)) + (.018 if j%7==3 else 0.)
        output.append(Event(f"{prefix}-{j:02}",t,b,b+delivery))
    return output


def fit(rows, linear, stamp="b"):
    if len(rows)<3 or len(set(r.tag for r in rows))!=len(rows):
        return {"status":"not_enough_distinct_events"}
    t=[r.a for r in rows]
    d=[getattr(r,stamp)-r.a for r in rows]
    if not all(isfinite(x) for x in t+d):
        return {"status":"nonfinite_input"}
    span=max(t)-min(t)
    center=fmean(t)
    centered=[x-center for x in t]
    energy=sum(x*x for x in centered)
    if linear and energy==0.:
        return {"status":"skew_unidentifiable_no_span",
                "event_count":len(rows), "span_s":span}
    offset=fmean(d)
    rate=sum(x*(y-offset) for x,y in zip(centered,d))/energy if linear else 0.
    return {"status":"candidate" if (not linear or span>=5.) else "short_window_only",
            "kind":"affine" if linear else "constant",
            "stamp":stamp,
            "event_count":len(rows),"span_s":span,
            "t0_a_s":center,"b_minus_a_at_t0_s":offset,
            "b_minus_a_at_a_zero_s":offset-rate*center,
            "relative_skew_ppm":rate*1e6}


def predict(model,t):
    return model["b_minus_a_at_t0_s"] + model["relative_skew_ppm"]*1e-6*(t-model["t0_a_s"])


def aligned_a(model,b):
    rate=model["relative_skew_ppm"]*1e-6
    # B-A = offset + rate * (A-t0); solve for A, do not evaluate at B.
    return (b - model["b_minus_a_at_t0_s"] + rate*model["t0_a_s"])/(1+rate)


def score(model,rows):
    e=[getattr(r,model["stamp"])-r.a-predict(model,r.a) for r in rows]
    t=[r.a for r in rows]; mt=fmean(t); me=fmean(e)
    den=sum((x-mt)**2 for x in t)
    rate=sum((x-mt)*(y-me) for x,y in zip(t,e))/den if den else None
    return {"rms_ms":1000*sqrt(fmean(x*x for x in e)),
            "mean_ms":1000*me, "trend_ppm":None if rate is None else 1e6*rate,
            "time_and_residual_ms":[[x,1000*y] for x,y in zip(t,e)]}


def verify():
    short=records([18.,18.13,18.26,18.39,18.52,18.65],"short")
    long=records([i*5.13+.07*(i%3) for i in range(17)],"long")
    hold=records([101.7,104.3,109.6,114.8,120.7,126.,132.2,139.5],"other")
    assert not {r.tag for r in hold}&{r.tag for r in short+long}
    assert min(r.a for r in hold)>max(r.a for r in long)
    report={}
    for name,rows,linear,stamp in (
        ("short_constant",short,False,"b"),("short_affine",short,True,"b"),
        ("long_constant",long,False,"b"),("long_affine",long,True,"b"),
        ("arrival_affine_negative_control",long,True,"arrival_b"),
    ):
        m=fit(rows,linear,stamp)
        report[name]={"model":m,"fit":score(m,rows),"heldout":score(m,hold)}
    la=report["long_affine"]
    lc=report["long_constant"]
    sc=report["short_constant"]
    sa=report["short_affine"]
    assert abs(la["model"]["relative_skew_ppm"]-165)<8
    assert abs(la["model"]["b_minus_a_at_a_zero_s"]-OFFSET)<.001
    assert la["heldout"]["rms_ms"]<1.
    assert lc["heldout"]["rms_ms"]>10.
    assert sc["heldout"]["rms_ms"]>14.
    assert sa["model"]["status"]=="short_window_only" and sa["heldout"]["rms_ms"]>10.
    assert sc["fit"]["rms_ms"]<.6 and sa["fit"]["rms_ms"]<.6
    assert lc["fit"]["trend_ppm"]>150 and abs(la["fit"]["trend_ppm"])<1e-7
    assert report["arrival_affine_negative_control"]["heldout"]["rms_ms"]>4.
    # Intentionally misapply a model trained on arrival timestamps to capture
    # timestamps; the metric now has the same capture-domain holdout reference.
    arrival_as_capture={**report["arrival_affine_negative_control"]["model"],"stamp":"b"}
    transfer=score(arrival_as_capture,hold)
    assert transfer["rms_ms"]>3.
    m=la["model"]
    assert max(abs(aligned_a(m,r.b)-r.a) for r in hold)<.0015
    for t in (0.,50.,135.):
        assert abs(aligned_a(m,t+predict(m,t))-t)<1e-12
    duplicate=[Event(str(i),5.,5.07,5.08) for i in range(3)]
    status=fit(duplicate,True)["status"]
    assert status=="skew_unidentifiable_no_span"
    # Reset-like discontinuity creates a distinct shift in a new window.
    jumped=[Event(r.tag,r.a,r.b+.017,r.arrival_b+.017) for r in hold]
    jump=score(m,jumped)
    assert abs(jump["mean_ms"]-17)<1.
    return {"reports":report,"zero_span":status,"new_epoch_negative_control":jump,"arrival_model_on_capture_holdout":transfer}


def residual_plot(a,b):
    aa=a["time_and_residual_ms"]
    bb=b["time_and_residual_ms"]
    assert [v[0] for v in aa]==[v[0] for v in bb]
    rows={k:[" "]*len(aa) for k in range(-8,9)}
    for mark, values in (("C",aa),("A",bb)):
        for i,(_,residual) in enumerate(values):
            k=round(residual)
            if not -8<=k<=8:
                continue
            rows[k][i] = mark if rows[k][i]==" " else "+"
    return ["C: constant, A: affine, +: overlap; x: event order; y: residual ms"] + [
        f"{k:+3d} |{''.join(rows[k])}|" for k in reversed(rows)
    ]


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--json",action="store_true")
    a=p.parse_args()
    r=verify()
    if a.json:
        print(json.dumps(r,indent=2,allow_nan=False))
    else:
        print("PASS: short/long residual slope, held-out epoch, inverse, jitter and arrival negative controls")
        for name,v in r["reports"].items():
            print(name, v["model"]["status"],
                  f"rate_ppm={v['model']['relative_skew_ppm']:.3f}",
                  f"fit_rms_ms={v['fit']['rms_ms']:.3f}",
                  f"fit_trend_ppm={v['fit']['trend_ppm']:.3f}",
                  f"heldout_rms_ms={v['heldout']['rms_ms']:.3f}",
                  f"heldout_trend_ppm={v['heldout']['trend_ppm']:.3f}")
        print("zero_span",r["zero_span"],"jump_ms",round(r["new_epoch_negative_control"]["mean_ms"],3))
        for line in residual_plot(r["reports"]["long_constant"]["fit"],r["reports"]["long_affine"]["fit"]):
            print(line)
