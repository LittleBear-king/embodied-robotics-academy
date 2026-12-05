from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction as Q
from json import dumps
from pathlib import Path

IDENTITY = ('paper-a','score-v1', 'complete')
# name, identities, units, values, execution (separate from numeric comparison)
CASES = (
    ('same_bytes',IDENTITY,IDENTITY,'m','m','1/1000','1/1000',True),
    ('different_scale',IDENTITY,IDENTITY,'m','mm','1/1000','1',True),
    ('within_closed',IDENTITY,IDENTITY,'mm','mm','1','5/4',True),
    ('outside_closed',IDENTITY,IDENTITY,'mm','mm','1','4/3',True),
    ('different_input',IDENTITY,('paper-b','score-v1','complete'),'mm','mm','1','1',True),
    ('different_rule',IDENTITY,('paper-a','score-v2','complete'),'mm','mm','1','1',True),
    ('coverage_changed',IDENTITY,('paper-a','score-v1','partial'),'mm','mm','1','1',True),
    ('missing_output',IDENTITY,IDENTITY,'mm','mm','1',None,True),
    ('not_run',IDENTITY,IDENTITY,'mm','mm','1','1',False),
    ('unknown_unit',IDENTITY,IDENTITY,'mm','tick','1','1',True),
    ('invalid_numeric',IDENTITY,IDENTITY,'mm','mm','1','1/0',True),
)
SCALE = {'m': 1000,'mm':1}
DELTA = Q(1,4)

def classify(case):
    name,a,b,ua,ub,xa,xb,actual = case
    reason = []
    out = {'id':name,'status':None,'reasons':reason,'delta_mm':None}
    differing = [field for field,l,r in zip(('input','rule','coverage'),a,b) if l!=r]
    if differing:
        reason.extend(differing)
        out['status'] = 'incomparable'
    elif not actual or xb is None or xa is None:
        reason.append('not_run' if not actual else 'output_missing')
        out['status'] = 'unresolved'
    elif ua not in SCALE or ub not in SCALE:
        reason.append('unit')
        out['status'] = 'incomparable'
    else:
        try:
            q = SCALE[ub]*Q(xb)-SCALE[ua]*Q(xa)
        except (ValueError, ZeroDivisionError):
            reason.append('numeric')
            out['status'] = 'invalid'
            return out
        out['delta_mm'] = str(q)
        out['status'] = ('exact' if (ua,xa)==(ub,xb) else 'canonical_equal') if q == 0 else 'within' if abs(q)<=DELTA else 'outside'
    return out

def factorial(cells):
    x = cells['00']
    a = cells['10'] - x
    b = cells['01'] - x
    i = cells['11'] - x - a - b
    return {'baseline':x,'a_at_zero':a,'b_at_zero':b,'interaction':i,
            'diagonal':cells['11']-x,'main_a_twice':2*a+i,'main_b_twice':2*b+i}

def whole():
    cards = [classify(x) for x in CASES]
    return {'cards':cards,'histogram':dict(Counter(c['status'] for c in cards)),
            'crossed': {name:factorial(dict(zip(('00','10','01','11'),val))) for name,val in
                     [('reversal',(10,14,12,10)),('same_diagonal_additive',(10,14,6,10)),
                      ('same_diagonal_null',(10,10,10,10))]}}

if __name__ == '__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    out=whole()
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf-8')
