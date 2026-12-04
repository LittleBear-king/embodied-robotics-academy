from hashlib import sha256
from pathlib import Path
import json,sys

def need(ok):
    if not ok:
        raise ValueError('independent static handoff mismatch')

p=Path(__file__).resolve().parent/'bundle'
o=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
need(set(o)=={'scope','engine','review','poses_world','manifest_sha256'})
need(o['scope']=='synthetic-static-only' and o['engine']=='3.11.0')
need(o['manifest_sha256']==sha256((p/'manifest.json').read_bytes()).hexdigest())
need(o['review']=={'base':'manifest_match','xml_modified':'digest_mismatch','poses_modified':'digest_mismatch',
                   'missing':'file_set_mismatch','version':'version_mismatch','wrong_schema':'schema_mismatch'})
need(o['poses_world']=={'A':{'base_marker':[1,2,0],'tool_marker':[4,2,0],'side_marker':[2,3,0]},
                         'B':{'base_marker':[1,2,0],'tool_marker':[1,5,0],'side_marker':[0,3,0]},
                         'C':{'base_marker':[1,2,0],'tool_marker':[2,0,0],'side_marker':[3,2,0]}})
print('3 independently hand-computed static poses / 5 package rejects passed')
