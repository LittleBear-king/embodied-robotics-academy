from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
import sys


def alternate():
    # For unit rod direction (cos,sin), inertia is J times the orthogonal projector.
    # Use the perpendicular unit directions; translate by the parallel axis theorem.
    perpendicular=((Q(0),Q(1)),(Q(-1),Q(0)),(Q(-4,5),Q(3,5)))
    for w,r,n,o,v,t in product(range(1,5),range(1,4),perpendicular,(-2,0,2),range(-2,3),(1,12)):
        j=Q(2*w*r*r)
        nx,ny=n
        yield j*nx**2,j*ny**2,j*nx*ny,j,j+2*w*o*o,t/j,j*Q(v*v,2),Q(t*t,2)/j


def main():
    got=json.loads(Path(sys.argv[1]).read_text())
    rows=[";".join(map(str,r)) for r in alternate()]
    expected=dict(schema="Z076-paper-v1",mass=["4","4"],center=[["0","0"],["0","0"]],
      compact=["0","4","0","4","20","3","8","18"],spread=["0","36","0","36","52","1/3","72","2"],
      tilted=["64/25","36/25","-48/25","4"],L_for_omega_x=["64/25","-48/25"],translation_energy="8",held_static_torque="0",
      inference=["no_unique_distribution","real_device_not_measured"],grid_count=len(rows),
      grid_digest=sha256(("\n".join(rows)+"\n").encode()).hexdigest())
    if expected!=got: raise SystemExit("independent report mismatch")
    print("PASS",len(rows),"orthogonal projector / parallel-axis calculation")


if __name__=="__main__":
    main()
