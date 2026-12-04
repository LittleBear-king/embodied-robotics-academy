"""Paper timeline only. No actual control, observation, device, time or media."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path

START=10; PAUSE=12; RESUME=18; LENGTH=6
IDENT=(4,'segment-A','paper-v1')
def evidence(value=5,stamp=17,kind='pose_sample',gen=4,segment='segment-A',cfg='paper-v1'):
    return dict(value=value,stamp=stamp,kind=kind,generation=gen,segment=segment,config=cfg)
CASES={
'state_resume':('observed',evidence()),
'state_zero':('observed',evidence(value=0)),
'entry_resume':('reenter',evidence(value=0,kind='entry_complete')),
'no_pose':('observed',None),
'old_pose':('observed',evidence(stamp=13)),
'future_pose':('observed',evidence(stamp=19)),
'wrong_epoch':('observed',evidence(gen=3)),
'wrong_segment':('observed',evidence(segment='segment-B')),
'wrong_config':('observed',evidence(cfg='paper-v2')),
'receipt_not_pose':('observed',evidence(kind='command_receipt')),
'entry_without_receipt':('reenter',evidence(value=0)),
'entry_wrong_anchor':('reenter',evidence(value=1,kind='entry_complete')),
}
def decide(mode,e):
    cursor=PAUSE-START
    if e is None: reason='missing_evidence'
    elif (e['generation'],e['segment'],e['config'])!=IDENT: reason='wrong_identity'
    elif not RESUME-2<=e['stamp']<=RESUME: reason='outside_evidence_window'
    elif e['kind']!=('pose_sample' if mode=='observed' else 'entry_complete'): reason='wrong_evidence_kind'
    elif mode=='reenter' and e['value']!=0: reason='wrong_entry_anchor'
    else: reason='ready'
    if reason!='ready': return dict(saved=cursor,resume_cursor=None,first=None,trace=None,verdict=reason)
    p=cursor if mode=='observed' else 0
    n=LENGTH-p
    a=e['value']
    points=[dict(wall=RESUME+j,phase=p+j,reference=str(a+Fraction((6-a)*j,n))) for j in range(n+1)]
    return dict(saved=cursor,resume_cursor=p,first=str(a),trace=points,verdict='ready')

def run():
    return dict(lesson='BF085',synthetic=True,ros_executed=False,identity=list(IDENT),duration=LENGTH,
                clock=[START,PAUSE,RESUME],pause_snapshots=[[t,PAUSE-START] for t in (PAUSE,14,17,RESUME)],
                naive_wall_phase=min(LENGTH,RESUME-START),cases={k:dict(mode=m,evidence=e,decision=decide(m,e))
                                                             for k,(m,e) in CASES.items()})
def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    s=json.dumps(run(),indent=2,sort_keys=True)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else:print(s,end='')
if __name__=='__main__':main()
