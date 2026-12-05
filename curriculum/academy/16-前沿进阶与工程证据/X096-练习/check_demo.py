from json import loads
from pathlib import Path
from sys import argv

paper=(
 ('turnover','descriptive',(1,1,1,0,1,0,1,0),[1,3,2,2],'1/8',['1/8','1/8'],[3,3],[2,2]),
 ('quiet_same_margins','descriptive',(1,0,1,1,0,0,1,1),[3,1,0,4],'1/8',['1/8','1/8'],[1,1],[0,0]),
 ('partial','descriptive',(1,1,1,None,1,0,1,None),[1,3,0,2],'1/2',['1/8','3/8'],[3,3],[0,2]),
 ('no_observed','descriptive',(None,)*8,[0,0,0,0],None,['-1/2','1/2'],[0,4],[0,4]),
 ('bool_wrong','invalid',None,None,None,None,None,None),
 ('wrong_contract','incomparable',None,None,None,None,None,None),
)
keys=('case','status','candidate','transitions','complete_case_delta','planned_delta','planned_improved','planned_regressed')
items=[]
for ident,status,alt,*tail in paper:
    items.append(dict(zip(keys,(ident,status,dict(zip('abcdefgh',alt)) if alt else None,*tail))))
want={'base':{'a':0,'b':0,'c':1,'d':1,'e':0,'f':0,'g':1,'h':1},'cases':items,
      'composition':{'stratum_differences':{'easy':'1/5','hard':'1/5'},'crude_marginals':['8/11','3/11'],
                     'crude_delta':'-5/11','standardized_half_half':'1/5'}}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X096 independent paper oracle mismatch')
print('X096 independent paper oracle passed')
