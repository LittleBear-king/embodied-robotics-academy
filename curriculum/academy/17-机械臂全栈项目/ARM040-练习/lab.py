from argparse import ArgumentParser
from itertools import product
from pathlib import Path
import json

limits={'fit_clearance':(2,None,'frame-A','mm','layout'),
        'hold_margin':(1,None,'pose-H','credit','calculation'),
        'duty_margin':(1,None,'cycle-C','credit','calculation'),
        'bus_wait':(None,3,'schedule-Q','tick','replay'),
        'supply_margin':(1,None,'window-P','credit','calculation'),
        'feedback_trace':(1,1,'era-E','flag','replay'),
        'outage_trace':(1,1,'incident-F','flag','replay')}
source='course-v1'
values=dict(zip(limits,[3,2,2,2,2,1,1]))

def witness(req,n):
    _,_,ctx,unit,method=limits[req]
    return [source,ctx,unit,method,n]

def row(req, evidence):
    floor,ceil,ctx,unit,method=limits[req]
    matched=[r[4] for r in evidence if r[:4]==[source,ctx,unit,method] and r[4] is not None]
    if not matched:
        return 'unknown'
    if len(set(matched))!=1:
        return 'conflict'
    v=matched[0]
    return 'fail' if (floor is not None and v<floor) or (ceil is not None and v>ceil) else 'pass'

def audit(evidence):
    rows={req:row(req,evidence.get(req,[])) for req in limits}
    tags=set(rows.values())
    stop={'pass'}==tags
    return {'rows':rows,'decision':'paper_pass' if stop else 'paper_reject' if 'fail' in tags else 'pending',
            'real_procurement_authority':'none'}

base={req:[witness(req,n)] for req,n in values.items()}
def override(req,*new):
    return {**base,req:list(new)}

cards={'all':base,
       'fit_equal':override('fit_clearance',witness('fit_clearance',2)),
       'fit_fail':override('fit_clearance',witness('fit_clearance',1)),
       'wait_equal':override('bus_wait',witness('bus_wait',3)),
       'wait_fail':override('bus_wait',witness('bus_wait',4)),
       'missing_duty':override('duty_margin'),
       'null_duty':override('duty_margin',witness('duty_margin',None)),
       'conflict':override('hold_margin',witness('hold_margin',1),witness('hold_margin',0)),
       'duplicate':override('hold_margin',witness('hold_margin',2),witness('hold_margin',2)),
       'wrong_method':override('outage_trace',[source,'incident-F','flag','layout',1]),
       'wrong_era':override('feedback_trace',[source,'era-old','flag','replay',1]),
       'wrong_unit':override('bus_wait',[source,'schedule-Q','ms','replay',2]),
       'wrong_ver':override('duty_margin',['old','cycle-C','credit','calculation',2]),
       'known_no_outage_trace':override('outage_trace',witness('outage_trace',0)),
       'fail_with_missing':{**override('fit_clearance',witness('fit_clearance',1)),'outage_trace':[]}}

def grid_row(req, state):
    n=values[req]
    fail={'fit_clearance':1,'duty_margin':0,'bus_wait':4}
    return {'P':[witness(req,n)],'F':[witness(req,fail[req])],
            'U':[],'X':[witness(req,n),witness(req,fail[req])]}[state]

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    path=p.parse_args().new_dir
    path.mkdir()
    grid={}
    for abc in product('PFUX',repeat=3):
        e={**base,**{k:grid_row(k,s) for k,s in zip(('fit_clearance','duty_margin','bus_wait'),abc)}}
        grid[''.join(abc)]=audit(e)
    report={'scope':'synthetic-course-only','cards':{k:audit(v) for k,v in cards.items()},'grid':grid}
    (path/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
