import json
from pathlib import Path
import sys
# For each band 4 equally likely orientations; only one yields +2.
# No +2: 3^3. All -2: 1^3. Fresh fixed band: 4^2 hits per selected world.
size=4**3
selected=size-3**3
expected={'sample_scores':[2,0,-2],'worlds':size,'fixed_pass':4**2,
          'scan_pass':selected,'maximum_counts':{'-2':1,'0':3**3-1,'2':selected},
          'selection_max_mean_contrast':'3/16',
          'split':{'total':size**2,'selected':selected*size,'pass':selected*4**2},
          'shared':{'total':4,'scan_pass':1}}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper threshold composition mismatch: {actual}')
print('64 paired-label worlds, fixed/scan contrast, 4096 split worlds and shared-sign witness verified')
