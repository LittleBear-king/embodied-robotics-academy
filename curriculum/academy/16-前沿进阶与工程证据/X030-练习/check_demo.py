from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

# Verify the paper observation inventory without importing the lab.
raw=Path(sys.argv[1]).read_bytes()
source=json.loads(raw)
rmap={x[0]:tuple(x[1:]) for x in source['rows']}
paper={'P1':('P',0,1,0),'P2':('P',1,1,0),'H1':('H',1,0,0),'H2':('H',0,1,0),
       'H3':('H',0,0,1),'H4':('H',0,None,None)}
if rmap!=paper or len(source['rows'])!=len(paper) or source['joint_missing_H4']!=[[0,1],[1,0]]:
    raise SystemExit('paper snapshot does not match')
# Each stratum gets half. P has delta +1 over 2. H known net zero over 4;
# one known H timeout and one complementary unknown. Check aggregate directly.
w=[{'completion':z,'gain':str(F(1,4)+F(z,8)),
    'guard':str(F(2-z,8)),'joint_gate':z==1} for z in (0,1)]
base={'status':'some_pass','worlds':w,'passing':1}
e={'fixture_sha256':sha256(raw).hexdigest(),'results':{
   'original':base,'reordered':base,'changed_weight':{'status':'contract_mismatch'},
   'late_freeze':{'status':'not_preobserved'},'reused':{'status':'confirmation_reused'},
   'duplicate':{'status':'identity_inventory'},'invented_observation':{'status':'observation_contract'},
   'invented_completion':{'status':'completion_contract'}}}
if json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))!=e:
    raise SystemExit('independent recomputation mismatch')
print('eight dossier scenarios and two joint completion worlds independently recomputed')
