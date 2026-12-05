from argparse import ArgumentParser
from itertools import product
from json import dumps
from pathlib import Path

# Observational claims include both accepted and rejected scope.
# Every record's identity is independent of its predicate.
def row(name, predicate, v='v1'):
    return (name,v,predicate)
ORIGINAL = (row('r1','a=1'),row('r2','b=1','v2'))
NEW_EVIDENCE = row('r4','b=1')
CASES=(
 ('nothing_established',()),
 ('joint_support',(row('r1','a+b=1'),row('r2','same_ac'),row('r3','same_bd'))),
 ('joint_reject',(row('r1','a+b=1'),row('r2','c=0'),row('r3','d=0'))),
 ('conflict',(row('r1','a=0'),row('r2','a=1'),row('r3','b=0'))),
 ('wrong_revision',ORIGINAL),
 ('same_statement_twice',(row('r1','a=1'),row('r2','a=1'))),
 ('bad_identity',(row('r1','a=1'),row('r1','b=1'))),
 ('unknown_predicate',(row('r1','m=1'),)),
 ('after_review',ORIGINAL+(NEW_EVIDENCE,)),
)
SYNTAX={'a+b=1','same_ac','same_bd','c=0','d=0','a=0','a=1','b=0','b=1'}

def satisfies(bits,p):
    a,b,c,d=bits
    return {'a+b=1':a+b==1,'same_ac':a==c,'same_bd':b==d,'c=0':not c,'d=0':not d,
            'a=0':not a,'a=1':a==1,'b=0':not b,'b=1':b==1}[p]

def adjudicate(card):
    id, rows=card
    out={'case':id,'status':None,'worlds':None,'bound':None,'quarantined':[],
         'passing_witness':None,'failing_witness':None}
    if len({k for k,_,_ in rows})!=len(rows) or any(p not in SYNTAX for _,_,p in rows):
        out['status']='invalid'
        return out
    out['quarantined']=sorted(k for k,v,_ in rows if v!='v1')
    applicable=[p for _,v,p in rows if v=='v1']
    worlds=[bits for bits in product((0,1),repeat=4) if all(satisfies(bits,p) for p in applicable)]
    out['worlds']=len(worlds)
    if not worlds:
        out['status']='inconsistent'
        return out
    sums=[sum(b) for b in worlds]
    out['bound']=[min(sums),max(sums)]
    out['passing_witness']=next((''.join(map(str,b)) for b in worlds if sum(b)>=2),None)
    out['failing_witness']=next((''.join(map(str,b)) for b in worlds if sum(b)<2),None)
    out['status']='supports' if min(sums)>=2 else 'refutes' if max(sums)<2 else 'unresolved'
    return out

def main():
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    a=p.parse_args()
    cards=[adjudicate(t) for t in CASES]
    if cards!=[adjudicate((k,tuple(reversed(r)))) for k,r in CASES]:
        raise RuntimeError('record order dependence')
    parent, child = cards[4], cards[-1]
    if parent['quarantined'] != child['quarantined'] or child['worlds'] >= parent['worlds']:
        raise RuntimeError('reopening did not preserve scope or narrow evidence')
    out={'cases':cards,
         'reopening':{'parent':'wrong_revision','child':'after_review','action':'append_independent_v1_record',
                      'parent_quarantine_retained':parent['quarantined']}}
    a.new_dir.mkdir()
    (a.new_dir/'report.json').write_text(dumps(out,sort_keys=True,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':
    main()
