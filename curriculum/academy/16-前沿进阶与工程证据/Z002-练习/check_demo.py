from collections import Counter
from json import loads
from pathlib import Path
from sys import argv

full=['800','7000','0','35/4','0']
paper=(
 ('baseline','exact_paper',[full],0),
 ('vis_mesh_ignored','exact_paper',[full],1),
 ('slider_moves','exact_paper',[['800','9000','0','45/4','0']],0),
 ('candidate_card_mass','finite_candidates',[['700','4000','1000','40/7','10/7'],full],0),
 ('unknown_card_mass','mass_unknown',None,0),
 ('missing_card','missing_member',None,0),
 ('extra_parent','unexpected_member',None,0),
 ('duplicated_card','invalid_identity',None,0),
 ('bad_frame','wrong_frame',None,0),
 ('bad_unit','wrong_unit',None,0),
 ('negative_mass','invalid_mass',None,0),
 ('origin_rebased_values','exact_paper',[['800','-1000','0','-5/4','0']],0),
)
cols=['mass_g','moment_x_g_mm','moment_y_g_mm','com_x_mm','com_y_mm']
keys=('case','status','points','ignored_visuals')
want={'columns':cols,'cards':[dict(zip(keys,x)) for x in paper],
      'status_counts':dict(Counter(x[1] for x in paper))}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('Z002 paper oracle mismatch')
print('Z002 independent paper oracle passed')
