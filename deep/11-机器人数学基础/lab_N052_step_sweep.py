"""Standard-library finite differences and an SVG from actual local measurements."""
import argparse
from math import exp, expm1, log10, isfinite, ulp

TARGET=exp(1)
STEPS=[10.0**(-k) for k in range(1,18)]

def fwd(fn,x,h):return (fn(x+h)-fn(x))/h
def ctr(fn,x,h):return (fn(x+h)-fn(x-h))/(2*h)
def errors(h):
    return abs(fwd(exp,1,h)-TARGET),abs(ctr(exp,1,h)-TARGET)

def svg():
    rows=[errors(h) for h in STEPS]
    def xp(h):return 70+(-log10(h)-1)*35
    def yp(e):return 45+max(0,min(12,-log10(e) if e else 12))*24
    data=['<svg xmlns="http://www.w3.org/2000/svg" width="690" height="410" viewBox="0 0 690 410">',
          '<rect width="690" height="410" fill="#fff"/>',
          '<g font-family="sans-serif" font-size="13" fill="#222">',
          '<text x="70" y="22">Finite-difference error: derivative of exp at x=1</text>',
          '<path d="M70 45V333H630" fill="none" stroke="#333"/>']
    for p in [1,4,7,10,13,16,17]:
        x=xp(10**-p)
        data.append(f'<text x="{x-12:g}" y="354">1e-{p}</text>')
    for p in [0,3,6,9,12]:
        y=yp(10**-p)
        data.append(f'<text x="17" y="{y+5:g}">1e-{p}</text>')
    data.extend(['<text x="313" y="380">step h (smaller to the right)</text>',
                 '<text x="132" y="400" fill="#245d8c">forward</text>',
                 '<text x="255" y="400" fill="#a03826">centered</text>',
                 '<text x="375" y="400">zero / below plotting floor is clipped</text>'])
    for i,color in [(0,"#245d8c"),(1,"#a03826")]:
        points=" ".join(f"{xp(h):.2f},{yp(e[i]):.2f}" for h,e in zip(STEPS,rows,strict=True))
        data.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/>')
    data.append('</g></svg>')
    return "\n".join(data)

def run():
    for fn,order_band in [(fwd,(1.98,2.05)),(ctr,(3.99,4.02))]:
        es=[abs(fn(exp,1,h)-TARGET) for h in [.04,.02,.01,.005]]
        assert all(order_band[0]<a/b<order_band[1] for a,b in zip(es,es[1:]))
    print("PASS independent f=exp derivative, first/second-order truncation")
    centered=[errors(h)[1] for h in STEPS]
    best=min(range(len(STEPS)),key=centered.__getitem__)
    assert 3<=best<=7
    assert centered[0]>10000*centered[best]
    assert centered[-2]>centered[best]+.1
    assert ctr(exp,1,1e-17)==0
    print(f"PASS interior best h={STEPS[best]:.0e} vs roundoff and collapse")
    assert 1+.25*ulp(1)==1 and 1-.25*ulp(1)==1
    assert 1+.5*ulp(1)==1 and 1-.5*ulp(1)!=1
    print("PASS asymmetric adjacent spacing and unavailable perturbation")
    for h in [1e-8,1e-12,1e-17]:
        stable=TARGET*(expm1(h)-expm1(-h))/(2*h)
        assert abs(stable-TARGET)<5e-15
    print("PASS stable independent analytic increment structure")
    quant=lambda x:round(exp(x)*1e6)/1e6
    assert ctr(quant,1,1e-9)==0
    assert abs(ctr(quant,1,.01)-TARGET)<1e-4
    assert ctr(abs,0,.01)==0 and fwd(abs,0,.01)==1 and fwd(abs,0,-.01)==-1
    print("PASS quantization and kink are distinct failures")
    assert "polyline" in svg() and all(isfinite(e) for h in STEPS for e in errors(h))
    print("PASS SVG uses the same computed error series")
    print("h,forward_abs,centered_abs")
    for h in STEPS:
        a,b=errors(h)
        print(f"{h:.0e},{a:.9g},{b:.9g}")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--svg",action="store_true")
    if p.parse_args().svg:print(svg())
    else:run()

