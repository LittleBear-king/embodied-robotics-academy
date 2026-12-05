from collections import Counter
from hashlib import sha256
from json import loads
from math import factorial
from pathlib import Path
from sys import argv

canonical=b'{"baseline":{"a":0,"b":1,"c":0,"d":1},"bound_delta_num":1,"guard_max":0,"roots":"abcd","scope":"paper-v1","scorer":"binary-guard-v1","unit":"root"}'
good={'delta_num':1,'denominator':4,'guards':0,'decision':True}
guard={'delta_num':1,'denominator':4,'guards':1,'decision':False}
paper=(
 ('exact','matched',good,True,True,True,[]),
 ('row_permutation','matched',good,True,True,False,[]),
 ('different_task_same_total','outcome_changed',good,True,False,False,[]),
 ('guard_trip','outcome_changed',guard,False,False,False,[]),
 ('different_threshold','contract_mismatch',None,None,None,None,['bound_delta_num']),
 ('different_baseline','contract_mismatch',None,None,None,None,['baseline']),
 ('different_unit','contract_mismatch',None,None,None,None,['unit']),
 ('cached_not_run','not_run',None,None,None,None,[]),
 ('missing_result','output_missing',None,None,None,None,[]),
 ('duplicate','invalid_output',None,None,None,None,[]),
 ('boolean_type','invalid_output',None,None,None,None,[]),
)
keys=('id','status','comparison','same_aggregate','same_task_mapping','same_raw_row_order','changed_fields')
want={'cards':[dict(zip(keys,x)) for x in paper],'contract_sha256':sha256(canonical).hexdigest(),
      'permutations_matching_mapping':factorial(4),'counts':dict(Counter(x[1] for x in paper))}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X095 independent paper oracle mismatch')
print('X095 independent paper oracle passed')
