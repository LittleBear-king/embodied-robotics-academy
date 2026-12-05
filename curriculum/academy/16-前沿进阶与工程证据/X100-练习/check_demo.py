from collections import Counter
from json import loads
from pathlib import Path
from sys import argv

# Wholly hand-derived: admissible words use only N,S and have at least 3 S.
y=('supported',1,1)
r=('refuted',2,0)
u=('unresolved',256,5)
paper=(
 ('full_synthetic_case',y,y,True,True,'synthetic_closure_ready'),
 ('new_condition_pending',y,('unresolved',2,1),True,True,'report_unresolved'),
 ('new_condition_refuted',y,r,True,True,'report_bounded_refutation'),
 ('artifact_pending',y,y,True,False,'handoff_pending'),
 ('new_seen_during_selection',y,('not_held_out',None,None),True,True,'keep_domain_only_no_transfer'),
 ('baseline_not_qualified',('incomparable',None,None),('incomparable',None,None),True,True,'comparison_blocked'),
 ('no_independent_recheck',y,y,False,True,'independent_recheck_pending'),
 ('unknown_in_both',u,u,True,True,'report_unresolved'),
 ('scope_card_malformed',y,('invalid',None,None),True,True,'invalid_material'),
 ('in_domain_fails',r,y,True,True,'report_bounded_refutation'),
)
def area(x):
    return dict(zip(('verdict','worlds','passing'),x))
cards=[dict(id=id,within=area(a),new=area(b),independent_recheck_recorded=c,artifact_check_recorded=d,disposition=e) for id,a,b,c,d,e in paper]
want={'report_scope':'synthetic-paper-only','deployment_verified':False,'external_release':False,
      'cards':cards,'counts':dict(Counter(c['disposition'] for c in cards))}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X100 independent paper oracle mismatch')
print('X100 independent paper oracle passed')
