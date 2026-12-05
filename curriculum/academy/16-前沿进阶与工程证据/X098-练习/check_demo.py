from collections import Counter
from json import loads
from pathlib import Path
from sys import argv

W='request_minimal_missing_witness'
C='clarify_contract_without_scoring'
U='limit_claim_or_open_new_design'
paper=[
 ('boundary','supported',['1/4','1/4'],2,None,'state_frozen_hit'),
 ('confirmed_negative','refuted',['1/8','1/8'],None,1,'state_frozen_miss'),
 ('interval_mixed','unresolved',['1/8','3/8'],2,1,W),
 ('missing_but_confirmed','supported',['1/4','1/2'],2,None,'state_frozen_hit'),
 ('wrong_unit','incomparable',None,None,None,C),
 ('wrong_scope','incomparable',None,None,None,C),
 ('future_probability','unsupported_question',None,None,None,U),
 ('cause_question','unsupported_question',None,None,None,U),
 ('permitted_summary_missing','permission_missing',None,None,None,'seek_approved_summary_not_raw_data'),
 ('invalid_counts','invalid_input',None,None,None,'return_for_data_correction'),
 ('all_unknown','unresolved',['0','1'],2,0,W),
 ('upper_on_edge','unresolved',['1/8','1/4'],2,1,W),
 ('guard_changed','unsupported_question',None,None,None,U),
]
keys=('id','disposition','interval','passing_count_witness','failing_count_witness','next')
want={'answers':[dict(zip(keys,p)) for p in paper],'counts':dict(Counter(p[1] for p in paper))}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X098 independent paper oracle mismatch')
print('X098 independent paper oracle passed')
