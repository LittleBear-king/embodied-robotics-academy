from collections import Counter
from json import loads
from pathlib import Path
from sys import argv

paper=(
 ('new_root_in_domain','eligible','new_root_only'),
 ('known_levels_new_pair','eligible','new_combination'),
 ('single_new_left','eligible','new_left_axis'),
 ('single_new_right','eligible','new_right_axis'),
 ('two_new_levels','eligible','new_both_axes'),
 ('reencoded_root','exposed',None),
 ('exposed_in_preview','exposed',None),
 ('unresolved_ancestry','unresolved',None),
 ('duplicate_selection_alias','exposed',None),
 ('changed_revision','different_contract',None),
 ('posthoc','exploratory',None),
 ('invalid_factor','invalid',None),
 ('unknown_access','unresolved',None),
)
want={'cards':[dict(zip(('id','eligibility','scope'),t)) for t in paper],
      'counts':dict(Counter(t[1] for t in paper)),
      'paired_arithmetic_separate_demo':{
       'seen_levels_pair': {'items':4,'roots':2,'row_mean':'1/2','root_mean':'0'},
       'new_left':{'items':2,'roots':2,'row_mean':'-1/2','root_mean':'-1/2'}}}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X094 independent paper oracle mismatch')
print('X094 independent paper oracle passed')
