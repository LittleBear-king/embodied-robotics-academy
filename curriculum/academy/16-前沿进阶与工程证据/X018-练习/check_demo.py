import json
from pathlib import Path
import sys

# Compute means directly from sums rather than area. Grid each position repeats
# 0,2,4 nine times, so total mean = 3 * 9*(0+2+4)/3.
expected={'thresholds':[0,1,2,4,6],
          'strict':[['1/2','1/2','1/2','0','0'],['1','1/2','1/4','1/4','0']],
          'ge_at_4':['1/2','1/4'],'mean_area':['2','5/2'],'cap3_area':['3/2','7/4'],
          'excess3':['1/2','3/4'],'worst_mass_3_8':['4','14/3'],
          'missing':{'pointwise':[['1/2','3/4'],['1/4','1/2'],['1/4','1/2'],['0','1/4'],['0','0']],
                     'mean':['5/4','11/4']},
          'grid':{'size':27,'area_sum':'54','tail_sums':['18','9','0']}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper loss profile mismatch: {actual}')
print('strict endpoints, direct means, capped area, fractional tail, missing band and 27 profiles verified')
