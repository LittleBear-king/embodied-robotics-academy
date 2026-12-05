from json import loads
from pathlib import Path
from sys import argv

Y,N,U='supported','unsupported','unresolved'
paper=(
 ('package_only','v1',0,[[1,1],[0,0],[0,0]],(N,N,N),'qualified_input'),
 ('owner_many','v1',50,[[1,1],[1,1],[0,0]],(Y,N,N),'qualified_input'),
 ('independent_same_data','v1',1,[[1,1],[2,2],[0,0]],(Y,Y,N),'qualified_input'),
 ('new_condition_weak_path','v1',2,[[1,1],[1,1],[2,2]],(Y,N,N),'qualified_input'),
 ('full_paper_chain','v1',2,[[2,2],[2,2],[2,2]],(Y,Y,Y),'qualified_input'),
 ('heldout_unsettled','v1',2,[[1,1],[2,2],[1,2]],(Y,Y,U),'qualified_input'),
 ('artifact_target_tradeoff','v1',1,[[2,2],[2,2],[0,0]],(Y,Y,N),'qualified_input'),
 ('boundary_not_exercised','v1',1,[[2,2],[1,2],[0,0]],(Y,U,N),'qualified_input'),
 ('wrong_scope','v2',4,None,None,'incomparable'),
 ('invalid_no_level','v1',4,None,None,'invalid'),
)
keys=('id','scope','reported_owner_runs','bounds','claims','status')
cards=[]
for a,b,c,d,states,f in paper:
    claims=dict(zip(('same_package','independent_recompute','new_condition'),states)) if states else None
    cards.append(dict(zip(keys,(a,b,c,d,claims,f))))
want={'cards':cards,'pairs':[
 ['independent_same_data','new_condition_weak_path','no_certain_order'],
 ['independent_same_data','owner_many','left_no_weaker'],
 ['independent_same_data','wrong_scope','incomparable_scope'],
 ['full_paper_chain','artifact_target_tradeoff','left_no_weaker'],
 ['artifact_target_tradeoff','boundary_not_exercised','left_no_weaker'],
 ['heldout_unsettled','new_condition_weak_path','no_certain_order'],
 ['owner_many','owner_many','certain_equal'],
]}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X093 paper oracle mismatch')
print('X093 paper oracle passed')
