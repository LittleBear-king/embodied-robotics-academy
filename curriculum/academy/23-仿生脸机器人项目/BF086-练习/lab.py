"""Synthetic expression table migration; no rendering, CAD or device."""
from argparse import ArgumentParser
import json
from pathlib import Path

SOURCE={'asset':'paper-v1','display':'smile','identity':'expression-07','unit':'paper_weight',
        'channels':{'lift':[0,2,0],'round':[1,0,1]}}
TARGET={'asset':'paper-v2','display':'smile','identity':'expression-07','unit':'paper_weight',
        'channels':['pucker_v2','accent_v2','lift_v2']}
RULES={'from':'paper-v1','to':'paper-v2','identity':'expression-07','unit':'paper_weight','slots':[0,1,2],
       'aliases':{'lift':'lift_v2','round':'pucker_v2','accent':'accent_v2'},
       'required':['lift_v2','pucker_v2'],'optional_defaults':{'accent_v2':0}}
CASES={
'approved_default':(SOURCE,TARGET),
'explicit_optional':(dict(SOURCE,channels={**SOURCE['channels'],'accent':[1,0,1]}),TARGET),
'absent_optional_dest':(SOURCE,dict(TARGET,channels=['lift_v2','pucker_v2'])),
'absent_required_dest':(SOURCE,dict(TARGET,channels=['lift_v2','accent_v2'])),
'missing_required_source':(dict(SOURCE,channels={'lift':[0,2,0]}),TARGET),
'duplicate_alias':(dict(SOURCE,channels={**SOURCE['channels'],'lift_v2':[0,2,0]}),TARGET),
'unknown_channel':(dict(SOURCE,channels={**SOURCE['channels'],'old_spare':[0,0,0]}),TARGET),
'wrong_version':(SOURCE,dict(TARGET,asset='paper-v3')),
'same_name_wrong_id':(SOURCE,dict(TARGET,identity='expression-08')),
'duplicate_destination':(SOURCE,dict(TARGET,channels=['lift_v2','pucker_v2','lift_v2'])),
'wrong_unit':(SOURCE,dict(TARGET,unit='other')),
'broken_sequence':(dict(SOURCE,channels=dict(SOURCE['channels'],round=[1,0])),TARGET),
'nonzero_optional_lost':(dict(SOURCE,channels={**SOURCE['channels'],'accent':[1,0,1]}),
                           dict(TARGET,channels=['lift_v2','pucker_v2'])),
}

def migrate(source,target):
    def reject(s):
        return dict(status=s,trace=None,provenance={})
    if (source['asset'],target['asset'])!=(RULES['from'],RULES['to']):return reject('version')
    if source['identity']!=target['identity'] or source['identity']!=RULES['identity']:return reject('identity')
    if not source['unit']==target['unit']==RULES['unit']:return reject('unit')
    if len(set(target['channels']))!=len(target['channels']) or set(target['channels'])-set(RULES['aliases'].values()):return reject('destination_layout')
    channels={}
    origin={}
    for name,v in source['channels'].items():
        allowed=set(RULES['aliases'].values())
        mapped=RULES['aliases'].get(name,name)
        if mapped not in allowed:return reject('unknown_channel')
        if mapped in channels:return reject('duplicate_semantic_channel')
        if len(v)!=len(RULES['slots']) or any(type(x) is not int for x in v):return reject('sequence')
        channels[mapped]=v
        origin[mapped]='source:'+name
    if any(c not in target['channels'] for c in RULES['required']):return reject('missing_required_destination')
    if any(c not in channels for c in RULES['required']):return reject('missing_required_source')
    degraded=False
    for k,value in RULES['optional_defaults'].items():
        if k not in target['channels']:
            if any(v!=value for v in channels.get(k,[])):return reject('nonneutral_optional_loss')
            origin[k]='absent_optional'
            degraded=True
        elif k not in channels:
            channels[k]=[value]*len(RULES['slots'])
            origin[k]='approved_default'
    trace=[dict(slot=i,values=[channels[k][i] for k in target['channels']]) for i in RULES['slots']]
    return dict(status='degraded_optional' if degraded else 'mapped',trace=trace,provenance=origin)

def main():
    p=ArgumentParser();p.add_argument('--new-dir',type=Path);d=p.parse_args().new_dir
    s=json.dumps(dict(lesson='BF086',synthetic=True,hardware_used=False,rules=RULES,
        cases={n:dict(source=a,target=b,result=migrate(a,b)) for n,(a,b) in CASES.items()}),
        indent=2,sort_keys=True)+'\n'
    if d:
        d.mkdir();(d/'report.json').write_text(s,encoding='utf-8')
    else: print(s,end='')
if __name__=='__main__':main()
