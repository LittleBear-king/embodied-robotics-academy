from argparse import ArgumentParser
from hashlib import sha256
from math import pi
from pathlib import Path
import json
import mujoco

names=('model.xml','poses.json')
joints={'shoulder','wrist_yaw'}
sites=('base_marker','tool_marker','side_marker')

def admit(manifest, parts, version):
    if set(manifest)!={'schema','mujoco','files'} or manifest['schema']!='paper-arm-v1':
        return 'schema_mismatch'
    if manifest['mujoco']!=version or version!='3.11.0':
        return 'version_mismatch'
    if set(manifest['files'])!=set(names) or set(parts)!=set(names):
        return 'file_set_mismatch'
    if any(sha256(parts[k]).hexdigest()!=manifest['files'][k] for k in names):
        return 'digest_mismatch'
    return 'manifest_match'

def forward(checked):
    config=json.loads(checked['poses.json'])
    if config.get('units')!='quarter-turn' or set(config['poses'])!={'A','B','C'}:
        raise ValueError('pose contract mismatch')
    model=mujoco.MjModel.from_xml_string(checked['model.xml'].decode('utf-8'))
    joint_ids={k:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_JOINT,k) for k in joints}
    site_ids={k:mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_SITE,k) for k in sites}
    if any(i<0 for i in (*site_ids.values(),*joint_ids.values())) or model.nq!=2 or model.njnt!=2:
        raise ValueError('fixture objects mismatch')
    if any(model.jnt_type[i]!=mujoco.mjtJoint.mjJNT_HINGE for i in joint_ids.values()):
        raise ValueError('fixture joint type mismatch')
    addr={k:model.jnt_qposadr[i] for k,i in joint_ids.items()}
    report={}
    for pose,q in config['poses'].items():
        if set(q)!=joints or any(type(v) is not int for v in q.values()):
            raise ValueError('joint input mismatch')
        d=mujoco.MjData(model)
        for k in joints:
            d.qpos[addr[k]]=q[k]*pi/2
        mujoco.mj_fwdPosition(model,d)
        report[pose]={k:[round(float(v),10)+0.0 for v in d.site_xpos[i]] for k,i in site_ids.items()}
    return report

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--new-dir',type=Path,required=True)
    out=p.parse_args().new_dir
    out.mkdir()
    b=Path(__file__).resolve().parent/'bundle'
    manifest=json.loads((b/'manifest.json').read_text(encoding='utf-8'))
    parts={k:(b/k).read_bytes() for k in names}
    states={'base':admit(manifest,parts,mujoco.__version__),
            'xml_modified':admit(manifest,{**parts,'model.xml':parts['model.xml']+b' '},mujoco.__version__),
            'poses_modified':admit(manifest,{**parts,'poses.json':parts['poses.json']+b' '},mujoco.__version__),
            'missing':admit(manifest,{'model.xml':parts['model.xml']},mujoco.__version__),
            'version':admit(manifest,parts,'0.0.0'),
            'wrong_schema':admit({**manifest,'schema':'other'},parts,mujoco.__version__)}
    if states['base']!='manifest_match':
        raise ValueError(states['base'])
    report={'scope':'synthetic-static-only','engine':mujoco.__version__,'review':states,
            'poses_world':forward(parts),'manifest_sha256':sha256((b/'manifest.json').read_bytes()).hexdigest()}
    (out/'report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n',encoding='utf-8')
