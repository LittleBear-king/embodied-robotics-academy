import json
from pathlib import Path
import sys

# One coarse discount interval contributes 3/4 of a normalized weight;
# the third coarse interval has decay 1/16. Telescope the two substeps.
report = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
expect = {'plain_J':['3','3'],'raw_wrong_W':['6','12'],
          'left_J':['33/16','99/64'],'zoh_normalized_J':['99/32','99/32'],
          'events_J':['33/16','33/16'],
          'grid':{'size':27,'same':27,'sum_J':'27/2','min_J':'-3','max_J':'9/2'}}
if report != expect:
    raise SystemExit(f'paper arithmetic: {report}')
print('five paired diagnostics, 27 split-invariant cases and analytic aggregate verified')
