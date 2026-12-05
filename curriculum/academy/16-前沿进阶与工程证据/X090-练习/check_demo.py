from json import loads
from pathlib import Path
from sys import argv

# Paper sets for rows 2 and 3: {0101,1010} and {0100,1000}.
PAPER=(
 ('nothing_established','unresolved',16,[0,4],[],'0011','0000'),
 ('joint_support','supports',2,[2,2],[],'0101',None),
 ('joint_reject','refutes',2,[1,1],[],None,'0100'),
 ('conflict','inconsistent',0,None,[],None,None),
 ('wrong_revision','unresolved',8,[1,4],['r2'],'1001','1000'),
 ('same_statement_twice','unresolved',8,[1,4],[],'1001','1000'),
 ('bad_identity','invalid',None,None,[],None,None),
 ('unknown_predicate','invalid',None,None,[],None,None),
 ('after_review','supports',4,[2,4],['r2'],'1100',None),
)
KEYS=('case','status','worlds','bound','quarantined','passing_witness','failing_witness')
want={'cases':[dict(zip(KEYS,r)) for r in PAPER],
      'reopening':{'parent':'wrong_revision','child':'after_review','action':'append_independent_v1_record',
                   'parent_quarantine_retained':['r2']}}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X090 paper oracle mismatch')
print('X090 paper oracle passed')
