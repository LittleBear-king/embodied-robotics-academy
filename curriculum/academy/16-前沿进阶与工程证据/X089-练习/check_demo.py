from collections import Counter
from json import loads
from pathlib import Path
from sys import argv

# Paper differences: row 2 all complete sums 0, last diff 0..1.
# Row 3 complete sums 0, double unknown diff 0..2.
# Row 4 fixed diff sum 3, missing candidate contributes -1..0.
# Row 5 fixed diff sum -2, two one-sided missing entries add -2..0.
paper = [
 ('complete_negative',['0','0'],6,'bounded_negative'),
 ('bounded_negative',['0','1/6'],5,'bounded_negative'),
 ('edge_open',['0','1/3'],4,'unresolved'),
 ('edge_supported',['1/3','1/2'],5,'supported'),
 ('negative_direction',['-2/3','-1/3'],4,'bounded_negative'),
 ('scope_changed',None,None,'scope_mismatch'),
 ('not_run',None,None,'not_run'),
 ('invalid_flag',None,None,'invalid'),
]
def denied(*why):
    return {'verdict':'reject','reasons':sorted(why),'projected_names':[]}
want={'cases':[dict(zip(('id','interval','matched_pairs','status'),r)) for r in paper],
      'counts':dict(Counter(r[3] for r in paper)),
      'mock_manifest':{
       'minimal':{'verdict':'mock_ready','reasons':[],'projected_names':['claim.txt','contract.txt','limitations.txt','replay.json']},
       'missing_limitations':denied('missing_required'),
       'restricted_override':denied('required_not_authorized','missing_required'),
       'unexpected_public':denied('unexpected_public'),
       'wrong_revision':denied('wrong_revision','missing_required'),
       'duplicate':denied('duplicate')}}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X089 paper oracle mismatch')
print('X089 paper oracle passed')
