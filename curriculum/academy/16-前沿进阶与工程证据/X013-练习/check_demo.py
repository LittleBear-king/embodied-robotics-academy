import json
from pathlib import Path
import sys

N='not_in_model_window'
expected={
 'cards':{'ramp':[['1','1'],['1','1']], 'touch':[['1','2'],[N,None]],
          'plateau':[['1','2'],['3','3']], 'endpoint_only':[[N,None],[N,None]],
          'hidden_tent':[['1','1'],['1','1']], 'at_start':[['initial','0'],[N,None]]},
 'table_size':3**3,
 # Nonnegative: 2*3*3, 1*2*3, 1*1*2, 1^3.
 # Positive: 1*3*3, 2*1*3, 2*2*1, 2^3.
 'stage_counts':[{'initial':18,'1':6,'2':2,N:1},{'initial':9,'1':6,'2':4,N:8}],
 'lipschitz_peaks':['-1/2','0','1'],
 'clock_box':['12','29/2'],'wrong_arrival_mid':'17'}
actual=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if actual!=expected:
    raise SystemExit(f'paper verification mismatch: {actual}')
print('six trajectories, 27 sign sequences, three envelopes and one clock box verified')
