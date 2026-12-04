"""Frozen answers and independent branch equations. No import of lab."""
import json,sys
from pathlib import Path

def req(ok,why):
    if not ok: raise SystemExit(why)

def check(d):
    req((d['lesson'],d['synthetic'],d['unit'],d['train'],d['fit_mae'])==
        ('BF071',True,'paper_tick','paper-A','0'),'identity')
    req(d['knots']=={'L':[[0,0],[2,4],[4,6]],'R':[[0,1],[2,3],[4,9]]},'knots')
    expected={'paper-B':[(1,1,3,1),(3,3,6,6),(5,4,8,10),(2,0,None,0)],
              'paper-C':[(1,1,1,3),(3,3,4,8)]}
    req(set(d['sessions'])==set(expected),'groups')
    for key, data in expected.items():
        expected_rows=[]
        for i,(l,r,yl,yr) in enumerate(data):
            for side,x,y in [('L',l,yl),('R',r,yr)]:
                if 0<=x<=4:
                    p=(2*x if x<=2 else x+2) if side=='L' else (1+x if x<=2 else 3*x-3)
                else: p=None
                reason='missing_target' if y is None else 'outside' if p is None else 'inside'
                expected_rows.append(dict(row=i,side=side,x=x,y=y,prediction=str(p) if p is not None else None,
                       reason=reason,residual=str(y-p) if p is not None and y is not None else None))
        req(d['sessions'][key]==expected_rows,key)
    def pack(total,valid,mae,ss,missing=0,outside=0):
        return dict(total=total,scored=valid,mae=mae,signed_sum=str(ss),missing=missing,outside=outside)
    req(d['per_session']=={'paper-B':{'L':pack(4,2,'1',2,1,1),'R':pack(4,4,'3/4',-1)},
                           'paper-C':{'L':pack(2,2,'1',-2),'R':pack(2,2,'3/2',3)}},'session scores')
    req(d['pooled']=={'L':pack(6,4,'1',0,1,1),'R':pack(6,6,'1',2)} and d['macro']=={'L':'1','R':'9/8'},'aggregation')
    print('BF071: 2 independent side models, 2 held-out sessions, 12 opportunities verified')

if __name__=='__main__':
    check(json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'demo/report.json').read_text()))
