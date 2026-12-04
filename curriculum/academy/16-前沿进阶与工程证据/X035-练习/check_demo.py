import json
import sys
from pathlib import Path

got=json.loads(Path(sys.argv[1]).read_bytes())
cases=(
 ("7/2 9/2","A","mapped","B"),
 ("10 10","B","mapped","B"),
 ("9 10",None,"uncertain_boundary","B"),
 ("10 11","B","mapped","B"),
 ("20 20","C","mapped","C"),
 ("30 30",None,"outside_window",None),
 ("-5/2 1/2",None,"uncertain_boundary","A"),
 (None,None,"era_mismatch","B"),
 (None,None,"outside_calibration",None),
)
expected=dict(rows={key:dict(bounds=span.split() if span is not None else None,tag=tag,
                            why=why,arrival_proxy=proxy)
                    for key,(span,tag,why,proxy) in zip("甲乙丙丁戊己庚辛壬",cases)},
              grid=[dict(time=t,tag=tag,measured=False) for t,tag in
                    zip((0,5,10,15,20,25,30),("A","A","B","B","C","C",None))],
              continuous=dict(linear_at_6="4",past_at_6="2"),
              downsample=dict(even=[1,1,1],odd=[-1,-1,-1],pair_means=["0","0","0"]))
if got!=expected:
    raise SystemExit("hand-built era/window/grid invariant mismatch")
print("nine interval rows, seven construct-only grid rows, continuous and alias contrasts")
