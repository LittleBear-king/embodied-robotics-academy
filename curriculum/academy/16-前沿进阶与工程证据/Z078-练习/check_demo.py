from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def alternate():
    for p,eta,r,a,dt in product(product((-2,0,2),repeat=4),
            (Q(1,2),Q(4,5),Q(1)),(Q(0),Q(1,2),Q(1)),(Q(0),Q(1,4)),(Q(1,2),Q(1))):
        absolute=dt*sum(map(abs,p))
        signed=dt*sum(p)
        plus=(absolute+signed)/2
        minus=(absolute-signed)/2
        assisted=4*a*dt
        loss=plus*(1/eta-1)+minus*(1-r)+assisted
        yield plus,minus,signed,absolute,plus/eta+assisted,minus*r,signed+loss,loss


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rs=[";".join(map(str,t)) for t in alternate()]
    exp=dict(schema="Z078-paper-v1",error=["0","1","-1","0"],mae="1/2",power=["2","6","-3","0"],
        a=["8","3","5","11","11","3/2","19/2","9/2"],b=["8","3","5","11","17","0","17","12"],
        squares=["4","8"],charge=["4","4"],missing=["true_electrical_energy","source_storage_state"],
        grid_count=len(rs),grid_digest=sha256(("\n".join(rs)+"\n").encode()).hexdigest())
    if got!=exp:raise SystemExit("independent report mismatch")
    print("PASS",len(rs),"signed and absolute reconstruction / energy ledger")


if __name__=="__main__":
    main()
