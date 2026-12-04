"""Offline replay receipt for the first nine RC labs (Python stdlib)."""
from pathlib import Path
from subprocess import run
from sys import executable
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
LABS=(
 ('001','lab.py',('replay contract 1 / 8','planner contract 8 / 8')),
 ('002','audit.py',('baseline TP=2 FP=5 FN=1 TN=0','duplicate/leak negative controls passed')),
 ('003','experts.py',('within=1 between=4 total=5',)),
 ('004','lineage.py',('causal MAE=3; illegal future baseline MAE=0','5 negative controls passed')),
 ('005','dimensions.py',('safe, uncertain, future','rejects verified')),
 ('006','benchmark.py',('fixed errors [-1,-2] ms; affine [0,0]','corrupted anchor [0,-2] rejected')),
 ('007','segments.py',('prefix invariant','3 negatives passed')),
 ('008','missing.py',('strict retains 2/7; bounded causal policy 3/7','no future/cross-mode fill')),
 ('009','retention.py',('archive=6; failed=4; positive cloning=1','3 negatives passed')),
)
def check(tag,code,stdout,expected):
    if code: raise ValueError(f'RC{tag}: exit {code}')
    if any(s not in stdout for s in expected): raise ValueError(f'RC{tag}: witness missing')
def main():
    for code,stdout,why in [(1,'valid','exit 1'),(0,'fabricated','witness missing')]:
        try: check('000',code,stdout,('valid',))
        except ValueError as e: assert str(e)==f'RC000: {why}'
        else: raise AssertionError(why)
    for tag,script,proof in LABS:
        path=ROOT/f'RC{tag}-练习'/script
        with TemporaryDirectory() as cwd:
            p=run([executable,'-B','-X','utf8',str(path)],capture_output=True,text=True,cwd=cwd,timeout=15,check=False)
        check(tag,p.returncode,p.stdout,proof)
        print(f'RC{tag}: {p.stdout.strip().splitlines()[-1]}')
    print('9/9 observable replay witnesses; negative receipt controls passed')
if __name__=='__main__': main()
