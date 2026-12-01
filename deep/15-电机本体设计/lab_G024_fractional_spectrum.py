from cmath import exp
from math import pi
from collections import Counter

PH = "ACBACB"
SGN = (1,-1,1,-1,1,-1)
ABC = "ABC"
CASES = ((9,4,-10),(12,5,0))
TOL = 1e-12


def layout_for(q,p,axis):
    # Reference offset is in fundamental electrical degrees.
    layout=[]
    for s in range(q):
        a=360*p*(s+0.5)/q-90-axis
        b=((a+30)%360)/60
        if abs(b-round(b))<TOL:
            raise ValueError(f"coil {s} lies on a phase-belt boundary")
        i=int(b)
        layout.append((PH[i],SGN[i]))
    return tuple(layout)


def slot_rows(q,layout):
    rows={p:[0]*q for p in ABC}
    for s,(p,sign) in enumerate(layout):
        rows[p][s]+=sign
        rows[p][(s+1)%q]-=sign
    return rows


def spectrum(q,layout,k):
    factor=2*(q//3)
    roots=[exp(2j*pi*(k%q)*s/q) for s in range(q)]
    return tuple(sum(c*z for c,z in zip(row,roots))/factor for row in slot_rows(q,layout).values())


def from_coils(q,layout,k):
    sums=dict.fromkeys(ABC,0j)
    for s,(p,sign) in enumerate(layout):
        sums[p]+=sign*(exp(2j*pi*k*s/q)-exp(2j*pi*k*((s+1)%q)/q))
    return tuple(x/(2*(q//3)) for x in sums.values())


def sequence(row):
    root=exp(2j*pi/3)
    return tuple(sum(x*root**(-j*mode) for j,x in enumerate(row))/3 for mode in (0,1,-1))


def report():
    for q,p,axis in CASES:
        layout=layout_for(q,p,axis)
        print(q, p, " ".join(ph+("+" if sign==1 else "-") for ph,sign in layout))
        print("k  k/p     |W_A|     |W_B|     |W_C|      |Z|       |T+|      |T-|")
        for k in range(p+3):
            a,b,c=map(abs,spectrum(q,layout,k))
            z,f,r=map(abs,sequence(spectrum(q,layout,k)))
            print(f"{k} {k/p:5.2f}  {a:.6f}  {b:.6f}  {c:.6f}   {z:.6f}  {f:.6f}  {r:.6f}")


def test():
    for q,p,axis in CASES:
        layout = layout_for(q,p,axis)
        assert Counter(phase for phase,_ in layout)==dict.fromkeys(ABC,q//3)
        assert set((s+1)%q for s in range(q))==set(range(q))
        assert abs(abs(spectrum(q,layout,p)[0])-(0.9452136366 if q==9 else 0.9330127019))<1e-9
        for k in range(0,2*q):
            row = spectrum(q,layout,k)
            assert max(map(abs,row)) <= 1+TOL
            assert max(abs(a-b) for a,b in zip(row,from_coils(q,layout,k))) < TOL
            assert max(abs(a-b.conjugate()) for a,b in zip(row,spectrum(q,layout,-k)))<TOL
            assert max(abs(a-b) for a,b in zip(row,spectrum(q,layout,k+q)))<TOL
            z,plus,minus=sequence(row)
            root=exp(2j*pi/3)
            assert max(abs(x-(z+plus*root**j+minus/root**j)) for j,x in enumerate(row))<TOL
        assert max(map(abs,spectrum(q,layout,0)))<TOL
        row3=spectrum(q,layout,3)
        assert abs(abs(row3[0])-(1/3**0.5 if q==9 else 0.5))<TOL
        assert abs(row3[0]-row3[1])<TOL
        assert max(map(abs,sequence(row3)[1:]))<TOL
        assert abs(sum(c*w for c,w in zip((1,-0.5,-0.5),row3)))<TOL
        assert abs(sum(c*w for c,w in zip((1,-0.5,-0.47),row3)))>0.0149
        assert max(abs(a-b.conjugate()) for a,b in zip(spectrum(q,layout,p),spectrum(q,layout,q-p)))<TOL
        for k in range(1,q):
            z=exp(2j*pi*k/q)
            norm=2*(q//3)
            for row,coef in zip(slot_rows(q,layout).values(),spectrum(q,layout,k)):
                acc=0
                w=[]
                for x in row:
                    acc+=x
                    w.append(acc)
                assert acc==0
                integrated=sum(val*z**s for s,val in enumerate(w))/norm
                assert abs((1-z)*integrated-coef)<TOL
    nine=layout_for(*CASES[0])
    twelve=layout_for(*CASES[1])
    assert abs(abs(spectrum(9,nine,1)[0])-0.0606617058)<1e-9
    assert abs(abs(spectrum(12,twelve,1)[0])-0.0669872981)<1e-9
    assert abs(spectrum(9,nine,2)[0])>0.13
    assert abs(spectrum(12,twelve,2)[0])<TOL
    assert all(twelve[s+6]==(twelve[s][0],-twelve[s][1]) for s in range(6))
    assert all(abs(x)<TOL for k in (2,4,6,8,10) for x in spectrum(12,twelve,k))
    try:
        layout_for(9,4,0)
    except ValueError:
        pass
    else:
        raise AssertionError("boundary ambiguity went undetected")
    for q,layout,total in ((9,nine,2.5),(12,twelve,2.25)):
        assert abs(sum(abs(spectrum(q,layout,k)[0])**2 for k in range(q))-total)<TOL
        rotated=layout[-1:]+layout[:-1]
        for k in range(q):
            root=exp(2j*pi*k/q)
            assert max(abs(a*root-b) for a,b in zip(spectrum(q,layout,k),spectrum(q,rotated,k)))<TOL
    fault=(("A",-1),)+twelve[1:]
    assert max(map(abs,spectrum(12,fault,0)))<TOL
    assert abs(abs(spectrum(12,fault,2)[0])-0.25)<TOL
    assert all(abs(abs(x)-1/12)<TOL for x in sequence(spectrum(12,fault,2)))
    print("PASS | two cases: assignment, direct DFT, aliases, phase modes, differences, Parseval, faulty reversal and low orders")


if __name__ == "__main__":
    report()
    test()
