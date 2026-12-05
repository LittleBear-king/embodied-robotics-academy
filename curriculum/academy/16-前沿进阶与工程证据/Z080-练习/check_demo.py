from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def alternate():
    forms="PFUABN"
    for seq in product(forms,repeat=5):
        masks=[sum(1<<i for i,s in enumerate(seq) if s==c) for c in forms]
        p,f,u,a,b,n=masks
        attempted=(p|f|u|a).bit_count()
        decided=(p|f).bit_count()
        successes=p.bit_count()
        def rate(x,y):return Q(x,y) if y else None
        yield (*(m.bit_count() for m in masks),5,attempted,decided,rate(successes,decided),
               rate(successes,attempted),Q(successes,5),rate((p|u).bit_count(),attempted))


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,r)) for r in alternate()]
    exp=dict(schema="Z080-paper-v1",counts=["5","3","1","1","1","1","12","10","8","5/8","1/2","5/12","3/5"],
      export_rows=13,conflict_rejected=True,history=[["C03","A1","r1","fail"],["C03","A2","r2","pass"]],
      correct_link=True,invalid_same_attempt=False,secondary_labels=["missing_reference","stop_event","precondition","not_started"],
      case_scope=["old_result_preserved","real_transfer_not_run"],grid_count=len(rows),
      grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if got!=exp:raise SystemExit("independent report mismatch")
    print("PASS",len(rows),"independent disjoint-set bitmask review")


if __name__=="__main__":
    main()
