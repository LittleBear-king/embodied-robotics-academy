"""Only printed fictional dots; exact mass-times-squared-length arithmetic."""
from fractions import Fraction as F
from itertools import product

M = {"g": F(1,1000), "kg": F(1)}
L = {"mm": F(1,1000), "cm": F(1,100), "m": F(1)}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def unpack(rows):
    out = []
    for m, mu, x, xu in rows:
        require(mu in M and xu in L, "unknown unit")
        mass, pos = F(m)*M[mu], F(x)*L[xu]
        require(mass > 0, "nonpositive mass in this fixture")
        out.append((mass,pos))
    require(bool(out), "empty fixture")
    return out

def direct(rows, a, au):
    require(au in L, "unknown origin unit")
    p = F(a)*L[au]
    core = unpack(rows)
    total = sum(m for m,x in core)
    center = sum(m*x for m,x in core)/total
    score = sum(m*(x-p)**2 for m,x in core)
    return total, center, score

def whole_grid(rows, a, au):
    # Independent canonical integer path on the gram/millimeter lattice.
    grams = {"g":1,"kg":1000}
    cells = {"mm":1,"cm":10,"m":1000}
    a_mm = F(a)*cells[au]
    terms = [(F(m)*grams[mu], F(x)*cells[xu]) for m,mu,x,xu in rows]
    require(a_mm.denominator == 1 and all(m.denominator == x.denominator == 1 for m,x in terms),
            "integer lattice scope")
    g = sum(int(m) for m,x in terms)
    gx = sum(int(m)*int(x) for m,x in terms)
    gxx = sum(int(m)*int(x)**2 for m,x in terms)
    return F(g,1000), F(gx,1000*g), (gxx - 2*a_mm*gx + a_mm*a_mm*g)/10**9

def caught(run):
    try:
        run()
    except ValueError:
        return
    raise RuntimeError("expected explicit reject")

def main():
    classroom = [(200,"g",0,"mm"),("0.1","kg",30,"mm"),(50,"g","-2","cm")]
    mass, center, raw = direct(classroom,0,"mm")
    require((mass,center,raw) == (F(7,20),F(1,175),F(11,100000)), "paper exact fixture")
    require(whole_grid(classroom,0,"mm") == (mass,center,raw), "cross units")
    center_score = direct(classroom,center,"m")[2]
    require(raw-center_score == mass*center**2, "about-axis identity")
    require(F(1)*M["g"]*L["mm"]**2 == F(1,10**9), "squared conversion")
    require(F(1)*M["g"]*L["mm"] != F(1,10**9), "negative lost square")
    cases = 0
    for pair in product((20,40),(10,30),(-40,0,30),(-30,10,40),(-20,0,20)):
        m,n,x,z,a = pair
        rows = [(m,"g",x,"mm"),(F(n,1000),"kg",F(z,10),"cm")]
        d = direct(rows,a,"mm")
        require(d == whole_grid(rows,a,"mm"), "integer expansion versus pointwise Fraction")
        mt, ct, score = d
        central = direct(rows,ct,"m")[2]
        require(score == central + mt*(ct-F(a,1000))**2, "axis identity")
        shifted = [(m,"g",x+10,"mm"),(n,"g",z+10,"mm")]
        ts, cs, qs = direct(shifted,a+10,"mm")
        require((ts,cs,qs)==(mt,ct+F(1,100),score), "same relative axis")
        cases += 1
    caught(lambda: direct([(20,"g",1,"g")],0,"mm"))
    caught(lambda: direct([(0,"g",1,"mm")],0,"mm"))
    caught(lambda: direct([],0,"mm"))
    print("mass center second moment:", mass, center, raw)
    print("centroid-centered second moment:", center_score)
    print("pointwise versus integer expansion cases:", cases)
    print("three invalid cases and lost square contrast passed")

if __name__ == "__main__":
    main()
