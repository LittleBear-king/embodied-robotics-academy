"""Replay RA011–RA020 with explicit markers and isolated working directories."""
from pathlib import Path
from subprocess import run
from sys import executable
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
MANIFEST=(
 ('bellman.py','legal stochastic backup=1 vs clairvoyant=2'),
 ('evaluate.py','fixed mixture=8/3'),
 ('value_iteration.py','residual 27/32 bounds error 27/8'),
 ('improve.py','stale partial patch drops 3 to 3/4'),
 ('backward.py','stage0 S/P=4/4; stage1=2/8'),
 ('async_update.py','stale and forward=(0,0,8); starvation fails'),
 ('error_bound.py','residual 1/100 can mean error 1'),
 ('masks.py','future-mask omission S=10'),
 ('model_gap.py','zero fitted residual; optimum 4 vs 3'),
 ('exact.py','16 exact grids match exhaustive policies'),
)
def verify(code,out,marker):
    if code!=0: raise ValueError('failed subprocess')
    if marker not in out: raise ValueError('missing observation')
def main():
    for status,out,reason in [(1,'marker','failed subprocess'),(0,'other','missing observation')]:
        try:verify(status,out,'marker')
        except ValueError as e:assert str(e)==reason
        else:raise AssertionError(reason)
    for n,(script,marker) in enumerate(MANIFEST,11):
        path=ROOT/f'RA{n:03d}-练习'/script
        with TemporaryDirectory() as wd:
            p=run([executable,'-B','-X','utf8',str(path)],cwd=wd,capture_output=True,text=True,timeout=15)
        try:verify(p.returncode,p.stdout,marker)
        except ValueError as err:raise RuntimeError(f'RA{n:03d}: {err}; {p.stderr}') from err
        print(f'RA{n:03d} replay verified')
    print('10/10 exact baseline fixtures; two false receipts rejected')
if __name__=='__main__':main()
