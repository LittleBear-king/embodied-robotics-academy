"""Re-run fixed RB081–089 accepted offline bytes, not anything resolved by name alone."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

PINS = (
    ('RB081-练习/io_contract.py','78de0cdd2167cce0b189fc10d1ddcab5ed60877c1a8351d06bbb204da4d5c9e0'),
    ('RB082-练习/action_scaling.py','42c3254c10284d132b26d4c9cf8f12b18fdb44138c2bce26ac39f7c858e33c61'),
    ('RB083-练习/zero_direction.py','b8436a4e49497706d783a4b5f084d49ba0a69ba190d1f37bed6fdb76cf80a508'),
    ('RB084-练习/main_loop_timing.py','03a0ed230ef7bf663ec27d5313df3dbaa53b9da446813bed11170328f515389d'),
    ('RB085-练习/stop_priority.py','6c5be1ae476343313d6490ffb6721e7d2792b44e4d4e70def4dfc6d6b3f5064f'),
    ('RB086-练习/start_conditions.py','4b7efb7b665ed3eea14a675a3f9d7123e11691238cc18b556c72c6a97ea613d2'),
    ('RB087-练习/offline_log_replay.py','0ac7d0b7ac7a3464aa008898b618e9f5bcd3b2501609c8708100885600b9b202'),
    ('RB088-练习/bench_evidence.py','5e6adecf2e9a4cb26e81bfeae90061e4aa4c89b78aecb9008210e6478b64a9fc'),
    ('RB089-练习/timeout_degrade.py','679417a8d90f23562b4728aca01f7db4036d132983ef3e6873b9038557be7612'),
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
    return {'suite':'paper-081-089-v1','fixtures':results,'physical_authorized':False,
            'hardware_validated':False}

if __name__=='__main__':
    if len(sys.argv)>2:
        raise SystemExit('at most one fixed course-root argument')
    print(json.dumps(stage(Path(sys.argv[1]) if len(sys.argv)==2 else DEFAULT),sort_keys=True))
