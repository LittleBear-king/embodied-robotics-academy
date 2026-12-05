import argparse
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path


def require(ok,msg):
    if not ok:
        raise SystemExit('failed: '+msg)


def row(n,e,m,f,s):
    return dict(target=4 if n!=8 else 8,seen=n,sse=e,maximum=m,full_mse=f,status=s)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('report',type=Path)
    d=json.loads(p.parse_args().report.read_text(encoding='utf-8'))
    require(set(d)==set('model freeze plan band band_witness cases counts nyquist guards scope physical grid'.split())
            and d['model']=='paper-ident-report-v1','schema')
    require(d['freeze']==['frozen-v1','paper-train','2'] and
            d['plan']==['paper-static','paper-periodic','paper-incomplete'],'frozen roles and hand slope')
    require(d['band']==['19/10','21/10'] and d['band_witness']==['1/5','9/10','11/10'],
            'tight band and physical-quantity witnesses')
    require(d['cases']==[row(4,'0','0','0','pass'),row(8,'8','1','1','fail'),
                          row(3,'0','0',None,'unknown')],'manual evaluation')
    require(d['counts']==[1,1,1],'preserve planned denominator')
    # Alternating residual autocorrelation; the DFT of this lag sequence
    # at Nyquist is its squared spectrum, independent of root-table transform.
    r=(1,-1)*4
    lag=[sum(r[i]*r[(i+j)%8] for i in range(8)) for j in range(8)]
    require(d['nyquist']==str(sum(lag[::2])-sum(lag[1::2])),'independent Nyquist power')
    require(d['guards']==['allowed','model_changed','model_changed','role_overlap']
            and d['scope']=='static_classroom_only' and d['physical']=='not_tested',
            'protocol and intended use boundaries')
    expected=[]
    for x,delta,missing,t in product(((1,2,1,2),(-1,1,-1,1)),
                                   product((F(-1,4),F(0),F(1,2)),repeat=4),(-1,0,2),(F(1,4),F(1,2))):
        active=set(range(4))-{missing}
        # Analytic residual list follows from synthetic output rule;
        # no rerun of the predictor is used here.
        magnitudes=sorted(abs(delta[i]) for i in active)
        squares=sum(j*j for j in magnitudes)
        if missing>=0:
            expected.append(row(3,str(squares),str(magnitudes[-1]),None,'unknown'))
        else:
            decision='fail' if any(j>t for j in magnitudes) else 'pass'
            expected.append(row(4,str(squares),str(magnitudes[-1]),str(squares/4),decision))
    require(d['grid']==expected,'independent analytic residual replay')
    print(f'Z050 PASS: 3 fixed groups, 4 freeze/role tests, band and spectrum, {len(expected)} scope replays')


if __name__=='__main__':
    main()
