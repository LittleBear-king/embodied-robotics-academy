"""Pure synthetic piecewise baseline. No real samples or external libraries."""
from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path
import json

FIT={'L':((0,0),(2,4),(4,6)),'R':((0,1),(2,3),(4,9))}
HOLD={
 'paper-B':[(1,1,3,1),(3,3,6,6),(5,4,8,10),(2,0,None,0)],
 'paper-C':[(1,1,1,3),(3,3,4,8)],
}

def validate(groups, knots):
    if set(groups)!= {'paper-A'} or groups.keys() & HOLD.keys():
        raise ValueError('split')
    for side in ('L','R'):
        k=knots[side]
        if len(k)<2 or any(q[0]>=r[0] for q,r in zip(k,k[1:])):
            raise ValueError('knots')

def evaluate(k,x):
    if x<k[0][0] or x>k[-1][0]: return None,'outside'
    for a,b in zip(k,k[1:]):
        if a[0]<=x<=b[0]:
            return a[1]+Fraction(x-a[0],b[0]-a[0])*(b[1]-a[1]),'inside'
    raise ValueError('interval')

def summary(rows):
    valid=[Fraction(r['residual']) for r in rows if r['residual'] is not None]
    return dict(total=len(rows),scored=len(valid),mae=str(sum(map(abs,valid))/len(valid)) if valid else None,
                signed_sum=str(sum(valid)),missing=sum(r['reason']=='missing_target' for r in rows),
                outside=sum(r['reason']=='outside' for r in rows))

def generate():
    validate({'paper-A':True},FIT)
    cases={}
    for sess,pts in HOLD.items():
        for i,(xl,xr,yl,yr) in enumerate(pts):
            for side,x,y in [('L',xl,yl),('R',xr,yr)]:
                pred,why=evaluate(FIT[side],x)
                reason='missing_target' if y is None else why
                cases.setdefault(sess,[]).append(dict(row=i,side=side,x=x,y=y,
                    prediction=None if pred is None else str(pred),reason=reason,
                    residual=None if pred is None or y is None else str(y-pred)))
    rows=[r for ss in cases.values() for r in ss]
    fit=[abs(y-evaluate(k,x)[0]) for k in FIT.values() for x,y in k]
    per={s:{p:summary([r for r in records if r['side']==p]) for p in ('L','R')}
         for s,records in cases.items()}
    pool={p:summary([r for r in rows if r['side']==p]) for p in ('L','R')}
    macro={p:str(sum(Fraction(scores[p]['mae']) for scores in per.values())/len(per))
           for p in ('L','R')}
    return dict(lesson='BF071',synthetic=True,unit='paper_tick',train='paper-A',knots=FIT,
                fit_mae=str(sum(fit)/len(fit)),sessions=cases,per_session=per,
                pooled=pool,macro=macro,
                cancellation='left complaints must not cancel right complaints')

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path)
    d=p.parse_args().new_dir
    s=json.dumps(generate(),sort_keys=True,indent=2)+'\n'
    if d:
        d.mkdir()
        (d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')

if __name__=='__main__': main()
