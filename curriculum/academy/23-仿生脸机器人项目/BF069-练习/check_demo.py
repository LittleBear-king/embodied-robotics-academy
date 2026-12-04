"""Independent algebra and fixed results; never reads hardware or imports lab."""
import json
from pathlib import Path
import sys

EXPECTED={'full':(0,0,0,0),'bare':(18,8,10,4),
          'zero':(16,8,8,2),'gap':(6,0,6,2),'friction':(4,0,4,1),
          'delay':(16,0,16,4),'skin':(20,4,16,7),'delay_skin':(12,4,8,3)}

def req(ok,msg):
    if not ok: raise SystemExit(msg)

def check(d):
    exact={'zero':[2]*8,'gap':[0,0,-1,-1,0,2,2,0],
           'friction':[0,0,-1,-1,0,1,1,0],
           'delay':[0,0,-4,-4,0,4,4,0],'skin':[0,0,2,2,2,-5,-7,-2]}
    req((d['lesson'],d['synthetic'],d['unit'])==('BF069',True,'paper_mark'),'identity')
    req(d['base']==[0,0,4,8,8,4,0,0] and d['target']==[2,2,2,6,12,8,2,0],'reference')
    req(d['slots']==list(range(8)) and d['corrections']==exact,'columns')
    req(d['excluded']==[dict(slot=8,reason='missing_target',residual=None),
                         dict(slot=9,reason='not_surface_endpoint',residual=None)],'excluded')
    windows={'whole':list(range(8)),'hold':[0,1,4,7],'move':[2,3,5,6]}
    req(d['windows']==windows and d['scores'].keys()==EXPECTED.keys(),'coverage')
    b=[y-x for x,y in zip(d['base'],d['target'])]
    req(b==list(map(sum,zip(*exact.values()))),'full closure')
    for n,(whole,hold,move,peak) in EXPECTED.items():
        signed={'bare':b,'full':[0]*8,
                'delay_skin':[a+b for a,b in zip(exact['delay'],exact['skin'])]}.get(n,exact.get(n))
        for w,ref in zip(windows,(whole,hold,move)):
            r=d['scores'][n][w]
            v=[signed[i] for i in windows[w]]
            req(r==dict(signed=v,sum_abs=ref,peak_abs=max(map(abs,v))),n+'/'+w)
        req(d['scores'][n]['whole']['peak_abs']==peak,n+' peak')
    print('BF069: 8 variants x 3 windows verified')

if __name__=='__main__':
    check(json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json').read_text()))
