from fractions import Fraction as F
from itertools import product

def affine(z,offset,gain):
    return offset+gain*z

def via_endpoints(z,offset,gain):
    left,right=offset-gain,offset+gain
    weight=(1+z)/2
    return left*(1-weight)+right*weight

def enclosure(lo,hi,offset,gain):
    return min(affine(lo,offset,gain),affine(hi,offset,gain)),max(affine(lo,offset,gain),affine(hi,offset,gain))

def eligibility(runtime, expected, fields):
    keys=("kind","axis","unit","frame","clock","stats","mask")
    if any(k not in runtime for k in keys) or "value" not in fields:
        return "unresolved"
    if any(runtime[k]!=expected[k] for k in keys):
        return "incompatible"
    return "offline-represented"

def require(ok,reason):
    if not ok: raise SystemExit(reason)

def main():
    a=(F(2),F(4))
    b=(F(8),F(-2))
    z=F(1,2)
    require((affine(z,*a),affine(z,*b))==(4,7),"paper different scales")
    require(affine(1,*a)==affine(1,*b)==6,"coincidence at endpoint")
    require(enclosure(F(-1,2),F(1,2),*b)==(7,9),"negative slope interval")
    r=dict(kind="offset",axis="paper-x",unit="cell",frame="synthetic",clock="case1",stats="frozen1",mask="active")
    require(eligibility(r,r,{"value"})=="offline-represented","typed")
    wrong={**r,"unit":"foreign"}
    require(eligibility(wrong,r,{"value"})=="incompatible","unit")
    absent={k:v for k,v in r.items() if k!="clock"}
    require(eligibility(absent,r,{"value"})=="unresolved","missing clock")
    n=0
    for c,k,d,p in product(range(-5,6),range(-5,6),range(1,13),range(-12,13)):
        if abs(p)>d: continue
        z=F(p,d)
        require(affine(z,c,k)==via_endpoints(z,c,k),"exact audit")
        n+=1
    m=0
    for c,k,lo,hi in product(range(-3,4),range(-3,4),range(-4,5),range(-4,5)):
        if lo>hi: continue
        values=[via_endpoints(F(t,4),c,k) for t in range(lo,hi+1)]
        require(enclosure(F(lo,4),F(hi,4),c,k)==(min(values),max(values)),"signed enclosure")
        m+=1
    q=F(3,8)
    intended=affine(q,*a)
    same=affine(F(1,4),*a)
    wrong=affine(F(1,4),*b)
    require((intended,same,wrong,wrong-intended)==(F(7,2),3,F(15,2),4),"error decomposition")
    print("z 1/2 -> A 4 B 7; z 1 coincides at 6; negative gain interval [7,9]")
    print("intended, quantized proper, quantized wrong",intended,same,wrong,"net error",wrong-intended)
    print("independent endpoint and interval checks",n,m)
if __name__=="__main__":
    main()
