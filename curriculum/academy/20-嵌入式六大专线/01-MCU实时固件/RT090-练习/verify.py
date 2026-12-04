from hashlib import sha256
from pathlib import Path
from subprocess import run
import sys

BASE = Path(__file__).resolve().parent
CASES = BASE/'cases'
ARTIFACTS = {
    'clock_contract.py':'baed4af2fa0b448b68707025ad74df36e583bb0be85cbd582d446f2cc77a0dcd',
    'order.py':'0c28be9fb01bfe68cc2638fa64ffe2f4fca44fe1e5c27d64cf2ea2944f2e33a9',
    'replay.py':'77a0188e6170e25d2cd3f1624e5f360f39b9786496480054e3bfd9d4fa13e32f',
    'fixture.csv':'c5f82320eb958c1eb36b72f88bf45767edb1b0b8615b90547d87687dec11552b',
    'verdict.py':'b16c3e6a5d1887da58bd102235ebc36174a02c7881d99c7a5540ecc866fc5160',
}
OUTPUTS = {
    'clock_contract.py':'d57a9686b54b54413582a94b23a92a78b731fd667247d67dcd400c98e8ac52f3',
    'order.py':'9d9b43175bcde8414cea4ec70875550f26808714f6cce3289063dce4d95b1cd0',
    'replay.py':'03a30d7deab6c87fb3866935aea681b92bfbfb7eb3fcc5c2076968c9954b05f1',
    'verdict.py':'3a01db348baf1dc94394a3e453a20b472312e24eccd28cccc1619b16f2e48806',
}

def digest(data):
    return sha256(data).hexdigest()

def reason(code, out, err, expected):
    if code != 0:
        return 'exit'
    if err:
        return 'stderr'
    if digest(out) != expected:
        return 'stdout'
    return 'ok'

def check_reason():
    expected=digest(b'example\n')
    table=[
        ((0,b'example\n',b''),'ok'),
        ((2,b'example\n',b''),'exit'),
        ((0,b'example\n',b'warning'),'stderr'),
        ((0,b'other\n',b''),'stdout'),
        ((2,b'other\n',b'warning'),'exit'),
    ]
    for inputs,wanted in table:
        if reason(*inputs,expected)!=wanted:
            raise RuntimeError(('report classifier',inputs,wanted))

def preflight():
    for name,expected in ARTIFACTS.items():
        p=CASES/name
        if p.is_symlink() or not p.is_file():
            raise RuntimeError(('missing or not a plain input',name))
        if digest(p.read_bytes())!=expected:
            raise RuntimeError(('input digest mismatch',name))

def main():
    check_reason()
    preflight()
    for name,expected in OUTPUTS.items():
        seen=[]
        for mode in ('-IB','-IOB'):
            p=run([sys.executable,mode,str(CASES/name)],cwd=BASE,
                  env={'LC_ALL':'C','PATH':'/usr/bin:/bin'}, capture_output=True,
                  timeout=10,check=False)
            status=reason(p.returncode,p.stdout,p.stderr,expected)
            if status!='ok':
                raise RuntimeError(('child report mismatch',name,mode,status,p.returncode))
            seen.append(p.stdout)
        if seen[0]!=seen[1]:
            raise RuntimeError(('report bytes differ across modes',name))
        print(name,'verified',digest(seen[0]))
    print('paper suite passed: 4 checks, 8 reports; not board validation')

if __name__=='__main__':
    main()
