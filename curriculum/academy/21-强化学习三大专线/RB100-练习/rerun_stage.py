"""Re-run fixed RB091–099 accepted offline bytes, not anything resolved by name alone."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PINS = (
    ('RB091-练习/artifact_binding.py', 'fe33a34d0a3bf75ed84fdedbe926eac65c3e482e727c4180a35e97658ed0dba1'),
    ('RB092-练习/data_lineage.py', 'dfc3fadc3b0f7a18ee7fcc77911156aa7b1b01285860ae1db0045253278fd0f9'),
    ('RB093-练习/training_cost_ledger.py', '3d1b3882abd7464eaff393156939b273cba005f303962099200d32b0a469424c'),
    ('RB094-练习/authorization_scope.py', '1c1548bf80915ab526cad87aa0f24f7f2fcf5b66f9a86f611ebc879b7cd5e0cd'),
    ('RB095-练习/heldout_ground.py', '598d112c80983b71d46fdcc3bd00c444842f78eea5a463d0cc2ef6f76a6e1d55'),
    ('RB096-练习/interlock_evidence.py', '2afcfa9a069847aed7453b13ebb1fb84d2aa8913d8a98c1e677ead819cf05a4e'),
    ('RB097-练习/worst_repeat.py', '66d43c51b0805487a6da409b03441e2d892a5c5e8014a01ab7df1abb4bec4571'),
    ('RB098-练习/independent_rerun.py', 'cf4f3012156a5685a74fb044d4462009ad0a52795f011f91adb3a5799c3aad28'),
    ('RB099-练习/retraction_conditions.py', 'b6048c4c3972fc8473d29e4f0a7f71ddf4e8535e2dce84ce698744084fae4feb'),
)
DEFAULT=Path(__file__).resolve().parents[1]

def invoke(blob, flag, args=()):
    return subprocess.run([sys.executable,flag,'-',*args],input=blob,capture_output=True,
                          check=True,timeout=15).stdout

def stage(base=DEFAULT):
    prepared=[]
    for rel,digest in PINS:
        blob=(base/rel).read_bytes()
        if sha256(blob).hexdigest()!=digest:
            raise ValueError('fixed offline digest mismatch: '+rel)
        prepared.append((rel,digest,blob))
    results={}
    for rel,digest,blob in prepared:
        for flag in ('-IB','-IOB'):
            invoke(blob,flag)
        a=invoke(blob,'-IB',('report',))
        b=invoke(blob,'-IOB',('report',))
        if not a or a!=b or not isinstance(json.loads(a),dict):
            raise ValueError('mode report invalid: '+rel)
        results[rel.split('-',1)[0]]={'input_sha256':digest,'report_sha256':sha256(a).hexdigest(),
                                     'both_modes_passed':True}
    return {'suite':'paper-091-099-v1','fixtures':results,'physical_authorized':False,
            'hardware_validated':False}

if __name__=='__main__':
    if len(sys.argv)>2:
        raise SystemExit('at most one fixed course-root argument')
    print(json.dumps(stage(Path(sys.argv[1]) if len(sys.argv)==2 else DEFAULT),sort_keys=True))
