from json import loads
from pathlib import Path
from sys import argv

paper=(
 ('ready_anchor','matched','Y','Y',True,3),
 ('higher_local_only','matched','Y','N',False,4),
 ('missing_permission','matched','?','?',False,4),
 ('mix_two_branches','matched','Y','N',False,4),
 ('wrong_interface','incomparable','Y','Y',False,4),
 ('wrong_metric','incomparable','Y','Y',False,4),
 ('not_replayable','not_replayed','Y','Y',False,None),
 ('mixed_issue','incomparable','N','N',False,4),
 ('missing_dependency_key','matched',None,None,False,4),
 ('available_fallback','matched','Y','Y',True,2),
 ('local_known_share_unknown','matched','Y','?',False,4),
)
keys=('id','technical','local','package','qualifies','input_card_teaching_count')
want={'cards':[dict(zip(keys,row)) for row in paper],
      'selected':'ready_anchor','eligible':['available_fallback','ready_anchor']}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('X092 independent paper oracle mismatch')
print('X092 independent paper oracle passed')
