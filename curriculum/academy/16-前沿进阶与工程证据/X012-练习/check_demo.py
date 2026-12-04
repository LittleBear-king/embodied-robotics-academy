import json
from pathlib import Path
import sys

# Whole window interval weights: hold [1,3,2,0], linear [1/2,2,5/2,1].
# Each free position sees 0+2+8 nine times. Fixed final contributes 4 in linear.
# Equality condition a+2b-c=8 gives (8,0,0) and (0,8,8).
expected={'rows_average':'4','whole_J':['30','26'],'whole_avg_W':['5','13/3'],
          'clip_J':['27','83/4'],'unknown_duration_s':'3','bounded_J':['6','36'],
          'wrong_arrival_zoh_J':'24','grid':{'size':27,'equal':2,'summed_J':['540','558']}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual != expected:
    raise SystemExit(f'paper geometry and coefficients: {actual}')
print('irregular window, clipped window, gap, clock counterexample and 27-cell coefficient proof verified')
