from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib,json,sys
L=F(2); EI=F(80)
def pack(x): return list(map(str,x))
def C(L,EI):
    return ((L**3/(3*EI),L**2/(2*EI)),(L**2/(2*EI),L/EI))
def tip(L,EI,P,M):
    a,b=C(L,EI)
    d=a[0]*P+a[1]*M
    ph=b[0]*P+b[1]*M
    return d,ph,(P*d+M*ph)/2
def fixed():
    P=F(3); a=F(1)
    K=C(L,EI)
    det=K[0][0]*K[1][1]-K[0][1]*K[1][0]
    cases={'point':pack(tip(L,EI,3,0)),
           'moment':pack(tip(L,EI,0,4)),
           'mixed':pack(tip(L,EI,2,2)),
           'uniform':pack((P*L**3/(8*EI),P*L**2/(6*EI),P**2*L**3/(40*EI))),
           'mid':pack((P*a*a*(3*L-a)/(6*EI),P*a*a/(2*EI),P*a**3/(3*EI)))}
    # Constant-slope proxy intended for a tip point force only.
    kx=K[0][0]
    ratio,stiff=F(2),F(80)
    u,v=F(1,20),F(1,30)
    f=F(2); x=f/30+f**3/1200
    return {'matrix':[pack(row) for row in K],'det':str(det),'cases':cases,
            'axial':{'compliance':str(L/40),'force2_x':str(2*L/40)},
            'proxy':{'training':'tip-point-force-to-tip-translation','p3_x':str(3*kx),
                   'angle':None,'uniform_gap':str(3*kx-F(cases['uniform'][0])),
                   'mid_gap':str(3*kx-F(cases['mid'][0]))},
            'networks':{'virtual':str(ratio**2/stiff),'series':str(u+v),'parallel':str(1/(1/u+1/v))},
            'nonlinear':{'origin_tangent':'1/30','load2_x':str(x),'load2_secant':str(x/f),
                         'load2_tangent':str(F(1,30)+3*f*f/1200)},
            'boundary':{'unblocked':pack((F(4,7),F(-2,7))),'blocked':pack((F(1,2),0)),'reaction_magnitude':'1/2'}}
def sweep():
    seq=hashlib.sha256(); n=0
    for L,EI,P,M in product(map(F,range(1,5)),map(F,(20,40,80)),range(-4,5),range(-3,4)):
        d,ph,u=tip(L,EI,P,M)
        if u<0: raise ValueError('energy')
        seq.update(f'{d};{ph};{u}\n'.encode('ascii'))
        n+=1
    return [n,seq.hexdigest()]
def main():
    if len(sys.argv)!=2: raise SystemExit('usage: lab.py NEW_DIR')
    dst=Path(sys.argv[1]); dst.mkdir()
    out={'schema':'Z067.paper.v1','scope':'synthetic-compliance-only','fixed':fixed(),'grid':sweep()}
    (dst/'report.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf8')
if __name__=='__main__': main()
