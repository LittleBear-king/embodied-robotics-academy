"""Independent expectations; checks candidate report and the frozen package."""
import hashlib,json,sys
from pathlib import Path

DEMO=Path(__file__).parent/'demo'
def req(ok,key):
    if not ok: raise SystemExit(key)

def main():
    root=DEMO/'package'
    r=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else DEMO/'report.json').read_text())
    digest=lambda name:hashlib.new('sha256',(root/name).read_bytes()).hexdigest()
    req(r==dict(lesson='BF070',synthetic=True,headless=True,scope='toy_only',
                manifest_sha256=digest('manifest.json'),
                files={name:digest(name) for name in ('model.json','witness.json')},
                probe=dict(target='sled',signed_track=[0,2,-2,0],return_error=0),
                unverified=['durability','load','real_contact','material','timing','assembly']),'receipt')
    print('BF070: distinct assets, 4 signed states and 6 unverified items confirmed')

if __name__=='__main__': main()
