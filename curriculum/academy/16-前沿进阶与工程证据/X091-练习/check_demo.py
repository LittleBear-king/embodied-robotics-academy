from json import loads
from pathlib import Path
from sys import argv

# On the paper sheet passing worlds contain no H/W and at least three S.
paper = (
 ('boundary_supported','supported',[1,1],[0,0],1,[True,True],1,'SSNS',None),
 ('dual_witness','unresolved',[0,1],[0,0],2,[True,True],1,'SSSN','SSNN'),
 ('marginal_trap','refuted',[0,1],[0,1],2,[True,True],0,None,'SSHN'),
 ('performance_refuted','refuted',[0,0],[0,0],1,[False,True],0,None,'SNNS'),
 ('alarm_refuted','refuted',[2,2],[1,1],1,[True,False],0,None,'HSSS'),
 ('scope_changed','incomparable',None,None,None,None,None,None,None),
 ('nothing_measured','unresolved',[-2,2],[0,4],256,[True,True],5,'NSSS','HHHH'),
 ('malformed','invalid',None,None,None,None,None,None,None),
 ('well_formed_partial_support','supported',[1,2],[0,0],2,[True,True],2,'SSSN',None),
 ('fixed_failure_even_when_unknown','refuted',[-2,1],[1,4],64,[True,False],0,None,'WHHH'),
)
keys=('case','status','scores','alarms','worlds','each_possible','joint_passing_worlds','passing','failing')
expected={'units':'abcd','baseline_count':2,'cards':[dict(zip(keys,t)) for t in paper]}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=expected:
    raise SystemExit('X091 independent paper oracle mismatch')
print('X091 independent paper oracle passed')
