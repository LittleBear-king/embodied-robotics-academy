from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import permutations
from json import dumps
from pathlib import Path

PIN = {'scope':'paper-v1','scorer':'binary-guard-v1','unit':'root','bound_delta_num':1,
       'guard_max':0,'roots':'abcd','baseline':{'a':0,'b':1,'c':0,'d':1}}
FIELDS=('scope','scorer','unit','bound_delta_num','guard_max','roots','baseline')
WANT=(('a',1,0),('b',1,0),('c',0,0),('d',1,0))
REORDER=(WANT[3],WANT[1],WANT[0],WANT[2])
def contract_bytes(contract):
    return dumps(contract,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def fingerprint(c):
    return sha256(contract_bytes(c)).hexdigest()
def evaluate(rows,c):
    if len(rows)!=len(c['roots']) or len({r[0] for r in rows})!=len(rows) or {r[0] for r in rows}!=set(c['roots']):
        return None
    if any(type(v) is not int or v not in (0,1) for _,s,g in rows for v in (s,g)):
        return None
    b=c['baseline']
    delta=sum(s-b[k] for k,s,_ in rows)
    g=sum(g for _,_,g in rows)
    return {'delta_num':delta,'denominator':len(rows),'guards':g,
            'decision': delta>=c['bound_delta_num'] and g<=c['guard_max']}

def assess(name,c,rows,executed=True):
    r={'id':name,'status':None,'comparison':None,'same_aggregate':None,
       'same_task_mapping':None,'same_raw_row_order':None,'changed_fields':[]}
    r['changed_fields']=[k for k in FIELDS if type(c.get(k)) is not type(PIN[k]) or c.get(k)!=PIN[k]]
    if set(c)!=set(PIN): r['changed_fields'].append('keyset')
    if r['changed_fields'] or fingerprint(c)!=fingerprint(PIN):
        r['status']='contract_mismatch'
        return r
    if not executed:
        r['status']='not_run'
        return r
    if rows is None:
        r['status']='output_missing'
        return r
    outcome=evaluate(rows,c)
    if outcome is None:
        r['status']='invalid_output'
        return r
    r['comparison']=outcome
    r['same_aggregate']=outcome==evaluate(WANT,PIN)
    r['same_task_mapping']=sorted(rows)==sorted(WANT)
    r['same_raw_row_order']=rows==WANT
    r['status']='matched' if r['same_task_mapping'] else 'outcome_changed'
    return r

def whole():
    cases=[
      ('exact',PIN,WANT,True),
      ('row_permutation',PIN,REORDER,True),
      ('different_task_same_total',PIN,(('a',0,0),('b',1,0),('c',1,0),('d',1,0)),True),
      ('guard_trip',PIN,(('a',1,0),('b',1,1),('c',0,0),('d',1,0)),True),
      ('different_threshold',{**PIN,'bound_delta_num':0},WANT,True),
      ('different_baseline',{**PIN,'baseline':{'a':1,'b':0,'c':1,'d':0}},WANT,True),
      ('different_unit',{**PIN,'unit':'row'},WANT,True),
      ('cached_not_run',PIN,WANT,False),
      ('missing_result',PIN,None,True),
      ('duplicate',PIN,(WANT[0],WANT[0],WANT[1],WANT[3]),True),
      ('boolean_type',PIN,(('a',True,0),)+WANT[1:],True),
    ]
    cards=[assess(*x) for x in cases]
    inv=sum(assess('perm',PIN,r)['status']=='matched' for r in permutations(WANT))
    return {'cards':cards,'contract_sha256':fingerprint(PIN),
            'permutations_matching_mapping':inv,'counts':dict(Counter(c['status'] for c in cards))}
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    r=whole()
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
