"""Replay ten concept fixtures by explicit path, isolated working directories."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
from sys import executable
ROOT=Path(__file__).resolve().parents[1]
NAMES=['lab.py','lab.py','reward.py','horizon.py','terminal.py','state.py',
       'belief.py','distribution.py','baseline.py','tiny.py']
WITNESSES=[None,None,'gated winner hold','physical-rate witness','step/recorder=4',
           'history=2/2','1/4; repeated','both means=2','graph=4 steps','tiny paths=3']
def check(num,code,output,expected):
    if code or (expected and expected not in output): raise ValueError(f'RA{num:03d} unverified')
def main():
    for code,out in [(1,'witness'),(0,'missing')]:
        try: check(10,code,out,'witness')
        except ValueError: pass
        else: raise AssertionError('stage accepted a bad receipt')
    for i,(name,marker) in enumerate(zip(NAMES,WITNESSES),1):
        path=ROOT/f'RA{i:03d}-练习'/name
        tests=path.with_name('test_lab.py')
        with TemporaryDirectory() as cwd:
            p=run([executable,'-B','-X','utf8',str(path)],cwd=cwd,text=True,capture_output=True,timeout=15)
            check(i,p.returncode,p.stdout,marker)
            if i<=2:
                args=[executable,'-B','-X','utf8','-m','unittest','discover','-s',str(path.parent),'-p',tests.name]
                t=run(args,cwd=cwd,text=True,capture_output=True,timeout=15)
                check(i,t.returncode,t.stderr,'OK')
        print(f'RA{i:03d} replay verified')
    print('10/10 offline concept fixtures; negative receipts verified')
if __name__=='__main__':main()
