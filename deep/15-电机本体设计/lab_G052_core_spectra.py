"""Manufactured spectra and derivative-square proxy; never a material loss law."""
from math import sin, cos, pi

# Each row: axial toy volume weight, two components of [cos coefficient, sin coefficient].
CASES = {
    "center":(2,{1:((.8,0.),(0.,0.)), 3:((.05,0.),(0.,0.))}),
    "tip":(1,{1:((.6,0.),(0.,.30)), 5:((0.,.10),(.04,0.))}),
    "return":(3,{1:((.4,0.),(.1,0.)), 2:((.02,0.),(0.,.06))}),
}

def comp(terms,t,axis):
    return sum(-n*terms[n][axis][0]*sin(n*t)+n*terms[n][axis][1]*cos(n*t)
               for n in terms)

def spectral(terms, include_all=True):
    return sum(n*n*(a*a+b*b)/2 for n,pair in terms.items()
               if include_all or n==1 for a,b in pair)

def near(a,b):
    assert abs(a-b)<2e-11,(a,b)

def main():
    npts=720
    full=funda=0.0
    for name,(w,terms) in CASES.items():
        s=spectral(terms)
        near(s,sum(sum(comp(terms,2*pi*j/npts,k)**2 for k in (0,1))
                   for j in range(npts))/npts)
        b=spectral(terms,False)
        assert s>b
        full+=w*s
        funda+=w*b
        print(name,'synthetic full',round(s,6),'omitted if only fundamental',round(s-b,6))
    near(full,1.3115)
    near(funda,1.12)
    # Flux loops with equal input component RMS, different sense/area.
    pts={name:[(cos(2*pi*j/npts),y(2*pi*j/npts))
                for j in range(npts)] for name,y in [("line",cos),("ellipse",sin),("mirror",lambda t:-sin(t))]}
    areas={}
    for name, p in pts.items():
        near(sum(a*a+b*b for a,b in p)/npts,1.0)
        areas[name]=sum(a*d-b*c for (a,b),(c,d) in zip(p,p[1:]+p[:1]))/2
    near(areas["line"],0)
    near(areas["ellipse"],-areas["mirror"])
    assert abs(areas["ellipse"]-pi)<5e-5
    print('PASS: independent derivative-square check, weighted domains, trajectory geometry')
    print('toy totals=',round(full,6),round(funda,6),'signed Bx-By area is not B-H loss')
    print('No actual material, field simulation, rating, or validation.')

if __name__=='__main__':
    main()
