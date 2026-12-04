"""Stage gate for a fictional JSON model, with no simulator or real inputs."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

FILES=('model.json','witness.json')
DEPENDENCIES=['python>=3.8','stdlib']
UNKNOWN=['durability','load','real_contact','material','timing','assembly']

def require(test,reason):
    if not test:
        raise ValueError(reason)

def get(root,name):
    p=root/name
    require(p.is_file() and not p.is_symlink(),'missing_or_wrong_kind_'+name)
    return p.read_bytes()

def gate(root):
    raw=get(root,'manifest.json')
    m=json.loads(raw)
    require(m.get('format')==1 and m.get('entry')==FILES[0],'manifest_entry')
    require(m.get('dependencies')==DEPENDENCIES,'runtime_contract')
    require(set(m.get('files',{}))==set(FILES),'asset_inventory')
    blobs={name:get(root,name) for name in FILES}
    require(all(sha256(buf).hexdigest()==m['files'][name] for name,buf in blobs.items()),
            'asset_digest')
    model,w=(json.loads(blobs[name]) for name in FILES)
    require(model.get('synthetic') is True and model.get('schema')==1,'model_schema')
    require(model.get('root')=='base' and model.get('nodes')==
            [['base',None],['sled','base'],['skin','sled']],'model_tree')
    require(model.get('target')==w.get('target')=='sled'
            and model.get('axis')==w.get('axis')=='+up'
            and model.get('unit')==w.get('unit')=='paper_tick','endpoint_contract')
    cmd=model.get('commands')
    g=model.get('gain')
    require(cmd==[0,1,-1,0] and all(type(x) is int for x in cmd) and type(g) is int
            and w.get('window')==list(range(4)),'probe_contract')
    track=[g*x for x in cmd]
    require(w.get('expected')==[0,2,-2,0] and track==w['expected'],'motion_probe')
    require(model.get('local_link')==[0,0] and model.get('missing_physical')==UNKNOWN,'scope')
    return dict(lesson='BF070',synthetic=True,headless=True,scope='toy_only',
                manifest_sha256=sha256(raw).hexdigest(),files=m['files'],
                probe=dict(target='sled',signed_track=track,return_error=track[-1]-track[0]),
                unverified=UNKNOWN)

def main():
    import sys
    p=ArgumentParser()
    p.add_argument('--package',type=Path,default=Path(__file__).parent/'demo/package')
    p.add_argument('--new-dir',type=Path)
    a=p.parse_args()
    try: report=gate(a.package)
    except (ValueError,KeyError,TypeError) as exc:
        print('REJECT: '+str(exc),file=sys.stderr)
        return 2
    s=json.dumps(report,sort_keys=True,indent=2)+'\n'
    if a.new_dir:
        a.new_dir.mkdir()
        (a.new_dir/'report.json').write_text(s,encoding='utf-8')
    else:
        print(s,end='')
    return 0

if __name__=='__main__': raise SystemExit(main())
