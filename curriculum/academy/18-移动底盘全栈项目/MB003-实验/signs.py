"""Offline synthetic chassis sign-identification fixtures. No hardware I/O."""
from itertools import product

def predict(ch, u, swap, dm, de):
    side = ch ^ swap   # 0=physical left, 1=physical right
    forward = u * dm[ch]
    wheel = [0, 0]
    wheel[side] = forward
    raw_ticks = de[ch] * forward
    return wheel, raw_ticks

def matches(samples, observe):
    found = []
    for sw in (0, 1):
        for dm in product((-1,1), repeat=2):
            for de in product((-1,1), repeat=2):
                for ch,u,w,k in samples:
                    pred,ticks = predict(ch,u,sw,dm,de)
                    if ticks != k or (observe and pred != w):
                        break
                else:
                    found.append((sw,dm,de))
    return found

def check():
    # World truth deliberately mirrors the harness, with independent encoder signs
    truth=(1,(-1,1),(-1,-1))
    samples=[(ch,u,*predict(ch,u,*truth)) for ch in range(2) for u in (-1,1)]
    blind=matches(samples, False)
    single=matches(samples[:2],True)
    full=matches(samples,True)
    broken=list(samples)
    ch,u,w,k=broken[-1]
    broken[-1]=(ch,u,w,-k)
    assert len(blind)==8 and len(single)==4 and full==[truth]
    assert not matches(broken,True)
    assert predict(0,1,*truth)[0]==[0,-1]
    print("encoder_only=8; one_wheel_marked=4; both_wheels_marked=1; contradictory=0")
    print("identified:",full[0])
if __name__=="__main__":
    check()
