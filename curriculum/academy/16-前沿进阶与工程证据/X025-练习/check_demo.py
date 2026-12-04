import json
from pathlib import Path
import sys

# Scale delta by 20; fourths-grid numerator is 20 - 3*easy - 13*hard.
# At hard counts 0,1,... positive cells =5,3,0,0,0.
expected={'deltas':['1/10','-2/5','1/4'],
          'prespecified':['59/80','29/40','1/80'],
          'hard_heavy':['49/80','29/40','-9/80'],
          'equal_tasks':['41/60','7/10','-1/60'],
          'boundary':['4/5','4/5','0'],
          'unknown_hard_delta_bounds':['1/80','1/16'],
          'grid':{'size':15,'calls':{'positive':8,'negative':7},'sum':'-1/4',
                  'minimum':'-2/5','maximum':'1/4'}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper weight check: {actual}')
print('four declared weight vectors, 15 simplex points, extrema and missing bound independently verified')
