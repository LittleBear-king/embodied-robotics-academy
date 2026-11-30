"""Make a new educational copy of pinned Git blobs. No fetch, checkout or hardware."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import os
import subprocess

parser=argparse.ArgumentParser()
parser.add_argument('repo',type=Path)
parser.add_argument('destination',type=Path)
args=parser.parse_args()
repo=args.repo.resolve()
out=args.destination.resolve()
prefix='src/mjlab_microduck/robot/xgoduck_roller'
commit='bbefb033cd32dbf9de995f8ed4e5318f524d542d'
if out.exists() or out.is_relative_to(repo) or repo.is_relative_to(out):
    parser.error('destination must be new and outside repository')
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}
def git(*params):
    return subprocess.check_output(['git','-C',str(repo),*params],env=env)
assert git('rev-parse','--verify',commit+'^{commit}').decode().strip()==commit
records=[]
for row in git('ls-tree','-rz',commit,'--',prefix,'LICENSE').split(b'\0'):
    if not row:
        continue
    h,name=row.split(b'\t',1)
    mode,kind,oid=h.decode().split()
    relative=name.decode()
    assert mode in ('100644','100755') and kind=='blob'
    assert relative=='LICENSE' or relative.startswith(prefix+'/')
    target=(out/relative).resolve()
    assert target.is_relative_to(out) and '..' not in Path(relative).parts
    data=git('cat-file','blob',oid)
    records.append((target,relative,oid,data))
assert records and any(x[1]==prefix+'/scene.xml' for x in records)
assert sum(len(x[3]) for x in records)<20_000_000
out.mkdir(parents=True,exist_ok=False)
inventory=[]
for target,rel,oid,data in records:
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(data)
    assert target.read_bytes()==data
    inventory.append(dict(path=rel,git_blob=oid,bytes=len(data),sha256=sha256(data).hexdigest()))
(out/'snapshot.json').write_text(json.dumps(dict(commit=commit,scope='pinned simulation assets; not manufacturing files nor deployable policy',files=inventory),ensure_ascii=False,indent=2)+'\n')
print('blob count',len(inventory),'output',out)
