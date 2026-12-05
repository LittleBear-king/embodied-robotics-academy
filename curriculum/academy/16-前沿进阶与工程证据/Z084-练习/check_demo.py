from pathlib import Path
from itertools import product
from hashlib import sha256
import json
import sys


def alternate():
    for a,u,d,v,s,r in product(range(3),range(3),range(3),range(3),range(9),range(4)):
        close=a+u+1+d
        e=s+r
        cases=[all(t in range(x,y) for t in range(s,e+1))
               for x in range(a,a+u+1) for y in range(close,close+v+1)]
        answer="valid" if all(cases) else "unknown" if any(cases) else "invalid"
        yield a,a+u,close,close+v,s,e,answer


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,row)) for row in alternate()]
    expected=dict(schema="Z084-paper-v1",permutations=24,
        structure=sorted("RAC"[:i]+"M"+"RAC"[i:] for i in range(4)),qualified=["RAMC"],
        acquisition=["valid","unknown","invalid","unknown","invalid","unknown"],
        guaranteed=["4","8","left_closed_right_open"],possible=["3","9","left_closed_right_open"],
        epochs=["epoch1:4:unique","epoch2:4:distinct"],missing=["actual_device_data","real_assembly_validation"],
        grid_count=len(rows),grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=expected: raise SystemExit("independent mismatch")
    print("PASS",len(rows),"order insertion and endpoint witnesses")
if __name__=="__main__":main()
