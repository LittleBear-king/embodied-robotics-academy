"""Fixed expected curves and independent combinatorial check."""
import json,sys
from pathlib import Path

def req(ok,key):
    if not ok:
        raise SystemExit(key)

def check(r):
    slopes={'00':6,'01':9,'10':8,'11':15}
    req(r['lesson']=='BF068' and r['synthetic'] is True,'identity')
    req(set(r['cells'])==set(slopes),'cells')
    for k, s in slopes.items():
        v=r['cells'][k]
        dt=1 if k.endswith('1') else 2
        req(v['rate']==3-dt and v['points']==[[i,i*dt,i*s] for i in range(4)],k)
    triples=[(b,c,9-b-c) for b in range(10) for c in range(10-b)]
    req(len(triples)==55,'independent diagonal count')
    expected={
      'single':(['00'],13**3,(6,0,0,0),(6,12,12,12),range(18,127,3)),
      'diagonal':(['00','11'],len(triples),(6,)+triples[0],(6,)+triples[-1],[45]),
      'three':(['00','01','10'],13,(6,2,3,0),(6,2,3,12),range(33,70,3)),
      'full':(['00','01','10','11'],1,(6,2,3,4),(6,2,3,4),[45]),
    }
    req(set(r['designs'])==set(expected),'design keys')
    for k,(used,n,a,b,w) in expected.items():
        req(r['designs'][k]=={'used':used,'count':n,'first':list(a),'last':list(b),
                              'predict_11_at_3':list(w)},k)
    req(r['direction_effect_at_3']==[6,18] and r['rate_effect_at_3']==[9,21],'contrasts')
    req(r['interaction_at_3']==21-9 and r['uncertain_slopes']==[6,9,8,None],'interaction/unknown')
    req(r['alternate_same_points']==16,'alternate on-grid coverage')
    req(r['full_off_grid']=={'cell':'11','x':4,'linear':60,'alternate':84},'off grid')
    print('BF068: 4 curves, 4 designs, 2 identical-on-grid laws verified')

if __name__=='__main__':
    check(json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json').read_text()))
