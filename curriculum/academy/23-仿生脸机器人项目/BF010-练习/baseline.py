#!/usr/bin/env python3
"""Freeze synthetic baseline and verify typed replay scope. No hardware I/O."""
from hashlib import sha256
import json

def stamp(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def review(manifest, trace):
    state={'binding':'verified'}
    if stamp(trace)!=manifest['trace_sha256'] or manifest['id']!=trace['baseline_id']:
        state['binding']='lineage_mismatch'
        return state
    neutral=manifest['neutral']
    thresholds=manifest['tolerance']
    last=-1
    withheld={k for k,v in manifest['axes'].items() if not v}
    for e in trace['events']:
        if e['t_ms']<=last:
            state['binding']='time_invalid'
            return state
        last=e['t_ms']
        for axis, value in e['target'].items():
            if axis in withheld or axis not in neutral or axis not in thresholds:
                state['binding']='target_outside_scope'
                return state
    if not trace['events']:
        return {'binding':'insufficient_replay'}
    final=trace['events'][-1]['seen']
    re={k:('not_in_scope' if k in withheld else 'unknown' if k not in final else
           'neutral' if abs(final[k]-n)<=thresholds[k] else 'not_neutral')
        for k,n in neutral.items()}
    state['return_checks']=re
    return state

def fixture():
    track={'baseline_id':'synthetic-v7','events':[
        {'t_ms':0,'target':{'lip_side':0},'seen':{'lip_side':0}},
        {'t_ms':30,'target':{'lip_side':3},'seen':{'lip_side':2}},
        {'t_ms':60,'target':{'lip_side':0},'seen':{'lip_side':1}},
        {'t_ms':80,'target':{'lip_side':0},'seen':{'lip_side':0}},
    ]}
    m={'id':'synthetic-v7','trace_sha256':stamp(track),'neutral':{'lip_side':0,'neck_roll':0,'cheek':0},
       'axes':{'lip_side':True,'neck_roll':False,'cheek':True},
       'tolerance':{'lip_side':0,'neck_roll':1,'cheek':1}}
    return m,track

if __name__=='__main__':
    m,tr=fixture()
    print(json.dumps({'manifest':m,'trace':tr,'review':review(m,tr)},sort_keys=True,indent=2))
