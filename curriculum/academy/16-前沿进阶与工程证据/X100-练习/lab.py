from argparse import ArgumentParser
from collections import Counter
from itertools import product
from json import dumps
from pathlib import Path

SYMBOLS={'N':(0,0),'S':(1,0),'H':(1,1),'W':(0,1)}
CLEAN=('S','S','S','N')
OPEN=('S','S','NS','N')
TRAP=('S','S','NH','N')
EMPTY=('NSHW',)*4
CASES=(
 ('full_synthetic_case',CLEAN,CLEAN,True,True,True,True),
 ('new_condition_pending',CLEAN,OPEN,True,True,True,True),
 ('new_condition_refuted',CLEAN,TRAP,True,True,True,True),
 ('artifact_pending',CLEAN,CLEAN,True,True,True,False),
 ('new_seen_during_selection',CLEAN,CLEAN,True,False,True,True),
 ('baseline_not_qualified',CLEAN,CLEAN,False,True,True,True),
 ('no_independent_recheck',CLEAN,CLEAN,True,True,False,True),
 ('unknown_in_both',EMPTY,EMPTY,True,True,True,True),
 ('scope_card_malformed',CLEAN,('S','','S','N'),True,True,True,True),
 ('in_domain_fails',TRAP,CLEAN,True,True,True,True),
)
def analyze(hand):
    if len(hand)!=4 or any(not g or len(set(g))!=len(g) or not set(g)<=SYMBOLS.keys() for g in hand):
        return {'verdict':'invalid','worlds':None,'passing':None}
    n,p=0,0
    for w in product(*hand):
        s,g=map(sum,zip(*(SYMBOLS[a] for a in w)))
        n+=1
        if s-2>=1 and g==0: p+=1
    return {'verdict':'supported' if p==n else 'refuted' if not p else 'unresolved','worlds':n,'passing':p}

def skip(reason):
    return {'verdict':reason,'worlds':None,'passing':None}

def close(case):
    name,within,new,base_ok,sealed,independent,artifact=case
    a=analyze(within) if base_ok else skip('incomparable')
    b=(analyze(new) if sealed else skip('not_held_out')) if base_ok else skip('incomparable')
    vr=(a['verdict'],b['verdict'])
    if not base_ok: disposition='comparison_blocked'
    elif 'invalid' in vr: disposition='invalid_material'
    elif 'refuted' in vr: disposition='report_bounded_refutation'
    elif not sealed: disposition='keep_domain_only_no_transfer'
    elif 'unresolved' in vr: disposition='report_unresolved'
    elif not independent: disposition='independent_recheck_pending'
    elif not artifact: disposition='handoff_pending'
    else: disposition='synthetic_closure_ready'
    return {'id':name,'within':a,'new':b,'independent_recheck_recorded':independent,
            'artifact_check_recorded':artifact,'disposition':disposition}

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    cards=[close(c) for c in CASES]
    out={'report_scope':'synthetic-paper-only','deployment_verified':False,'external_release':False,
         'cards':cards,'counts':dict(Counter(c['disposition'] for c in cards))}
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf-8')
