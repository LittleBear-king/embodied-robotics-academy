from collections import Counter
from json import loads
from pathlib import Path
from sys import argv

paper = (
 ('same_bytes','exact',[], '0'),
 ('different_scale','canonical_equal',[], '0'),
 ('within_closed','within',[], '1/4'),
 ('outside_closed','outside',[], '1/3'),
 ('different_input','incomparable',['input'], None),
 ('different_rule','incomparable',['rule'], None),
 ('coverage_changed','incomparable',['coverage'], None),
 ('missing_output','unresolved',['output_missing'], None),
 ('not_run','unresolved',['not_run'], None),
 ('unknown_unit','incomparable',['unit'], None),
 ('invalid_numeric','invalid',['numeric'], None),
)
rag = ('baseline','a_at_zero','b_at_zero','interaction','diagonal','main_a_twice','main_b_twice')
# A: +4/-2; B: +2/-4. The differences between those slopes both equal -6.
# The two other cases have constant slopes +4/-4 or 0/0.
case_values = {
 'reversal':(10,4,2,-6,0,2,-2),
 'same_diagonal_additive':(10,4,-4,0,0,8,-8),
 'same_diagonal_null':(10,0,0,0,0,0,0),
}
want={'cards':[dict(zip(('id','status','reasons','delta_mm'),r)) for r in paper],
      'histogram':dict(Counter(r[1] for r in paper)),
      'crossed':{k:dict(zip(rag, v)) for k,v in case_values.items()}}
if loads(Path(argv[1]).read_text(encoding='utf-8')) != want:
    raise SystemExit('X088 independent oracle mismatch')
print('X088 independent oracle passed')
