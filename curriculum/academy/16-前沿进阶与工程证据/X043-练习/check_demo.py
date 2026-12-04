import json
from pathlib import Path
import sys

dark=dict(preclip="2 5 8".split(),output="2 5 8".split(),max_cells=[3],unique_peak=3,
          clipped=[],at_high=[],over_threshold=1,mean="5",signature="2 5 8".split())
bright=dict(preclip="4 10 16".split(),output="4 10 10".split(),max_cells=[2,3],unique_peak=None,
            clipped=[3],at_high=[2,3],over_threshold=2,mean="8",signature="4 10 10".split())
mirror=dark|dict(preclip="8 5 2".split(),output="8 5 2".split(),max_cells=[1],unique_peak=1)
want={
 "base":dark|dict(geometry="G1",light="1",readout="1",scope="reference"),
 "light":bright|dict(geometry="G1",light="2",readout="1",scope="illumination_only"),
 "readout":bright|dict(geometry="G1",light="1",readout="2",scope="readout_changed"),
 "geometry":mirror|dict(geometry="G2",light="1",readout="1",scope="geometry_changed"),
 "missing_geometry":bright|dict(geometry=None,light="2",readout="1",scope="geometry_unknown"),
 "offset_product":dark|dict(geometry="G1",light="1/2",readout="2",scope="readout_changed"),
}
got=json.loads(Path(sys.argv[1]).read_bytes())
if got!=want:
    raise SystemExit("paper geometry/admissibility/clip evidence mismatch")
print("six hand-derived identity and photometry rows, clipping vs ties verified")
