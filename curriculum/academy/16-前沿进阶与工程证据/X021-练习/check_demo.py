import json
from pathlib import Path
import sys

# Direct pooled sum of squares=22 over 6 rows. Balanced groups may be
# expanded with weight 2 for each A row and weight 1 for each B row:
# grand mean 5/2 and squared deviations totaling 30 over 8 weighted rows.
# Six independent signs give variance sum: (4+4)/4 + (1+1+1+1)/16.
expected={'case':{'pooled_rows':['3','5/3','2','11/3'],
                  'equal_groups':['5/2','3/2','9/4','15/4']},
          'grid':{'size':2**6,'mean':'0','mean_variance':'9/4','row_variance':'5',
                  'covariance':['4','0'],'mean_square_sum':'144','independence_naive':'5/4'}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper variance check: {actual}')
print('two finite decompositions and 64 random-effects worlds verified by independent algebra')
