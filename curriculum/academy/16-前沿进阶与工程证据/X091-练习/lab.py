from argparse import ArgumentParser
from itertools import product
from json import dumps
from pathlib import Path

UNITS = "abcd"
BASE = (0,1,0,1)
TRAITS = {'N':(0,0),'S':(1,0),'H':(1,1),'W':(0,1)}
CASES = (
 ('boundary_supported','v1',('S','S','N','S')),
 ('dual_witness','v1',('S','S','NS','N')),
 ('marginal_trap','v1',('S','S','NH','N')),
 ('performance_refuted','v1',('S','N','N','S')),
 ('alarm_refuted','v1',('H','S','S','S')),
 ('scope_changed','v2',('S','S','N','S')),
 ('nothing_measured','v1',('NSHW',)*4),
 ('malformed','v1',('S','','N','S')),
 ('well_formed_partial_support','v1',('S','S','S','NS')),
 ('fixed_failure_even_when_unknown','v1',('W','NSHW','NSHW','NSHW')),
)

def adjudicate(card):
    k,rule,cells=card
    r={'case':k,'status':None,'scores':None,'alarms':None,'worlds':None,
       'each_possible':None,'joint_passing_worlds':None,'passing':None,'failing':None}
    if rule!='v1':
        r['status']='incomparable'
        return r
    if len(cells)!=len(UNITS) or any(not cell or len(set(cell))!=len(cell) or not set(cell)<=TRAITS.keys() for cell in cells):
        r['status']='invalid'
        return r
    p_ok, a_ok = False, False
    scores, alarms = [], []
    for world in product(*(sorted(cell) for cell in cells)):
        values = [TRAITS[x] for x in world]
        ds = sum(x for x,_ in values)-sum(BASE)
        alarm = sum(y for _,y in values)
        scores.append(ds)
        alarms.append(alarm)
        p_ok |= ds>=1
        a_ok |= alarm==0
        if ds>=1 and alarm==0:
            r['passing'] = r['passing'] or ''.join(world)
            r['joint_passing_worlds'] = (r['joint_passing_worlds'] or 0)+1
        else:
            r['failing'] = r['failing'] or ''.join(world)
    r['status']='unresolved' if r['passing'] and r['failing'] else 'supported' if r['passing'] else 'refuted'
    r['worlds']=len(scores)
    r['scores']=[min(scores),max(scores)]
    r['alarms']=[min(alarms),max(alarms)]
    r['each_possible']=[p_ok,a_ok]
    r['joint_passing_worlds']=r['joint_passing_worlds'] or 0
    return r

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    report={'units':UNITS,'baseline_count':sum(BASE),'cards':[adjudicate(c) for c in CASES]}
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
