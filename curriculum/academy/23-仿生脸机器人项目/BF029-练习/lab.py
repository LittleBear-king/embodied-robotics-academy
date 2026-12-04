"""Synthetic thermal traces. No device I/O; all marks are invented, not degrees."""
import argparse
import csv
from pathlib import Path

MODES = ("shell-only", "independent-low", "independent-high",
         "shell-gap", "wrong-placement", "outside-session")

def rows():
    for mode in MODES:
        for minute in range(31):
            env = 20 + minute // 15
            shell = env + min(12, minute)
            sensor = "shell-A"
            if (mode == "shell-gap" and minute in (18,19,20)) or (mode == "outside-session" and minute == 30):
                shell = None
            if mode == "wrong-placement" and minute >= 20:
                sensor = "mount-B"
            internal = None
            if mode.startswith("independent"):
                internal = env + min(12,minute) + min(minute,4 if mode == "independent-low" else 15)
            yield mode, minute,env,shell,sensor,internal

def summarize(series):
    accepted=[(minute,shell-env) for _,minute,env,shell,sensor,_ in series
              if shell is not None and sensor == "shell-A"]
    ambient_diff = max((v for _,v in accepted),default=None)
    internal = [w for *_,w in series if w is not None]
    values = dict(accepted)
    endpoint = values.get(30)
    window = [values.get(t) for t in range(25,31)]
    plateau = ("unknown" if any(v is None for v in window) else
               "flat-shell-window" if max(window)==min(window) else "nonflat-shell-window")
    return len(accepted),ambient_diff,endpoint,plateau,len(internal),max(internal,default=None),0

def export(path):
    path.mkdir(exist_ok=False)
    rr=list(rows())
    for name,head,data in (
        ("record.csv",("case","minute","ambient_marks","shell_marks","placement","internal_marks"),rr),
        ("summary.csv",("case","shell_observed","max_shell_rise_seen","shell_endpoint_rise",
           "shell_25_30","internal_observed","internal_max_seen","effects"),
         [(mode,*summarize([r for r in rr if r[0]==mode])) for mode in MODES]),
    ):
        with (path/name).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(head);w.writerows(data)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF029: six synthetic half-hour plans; no device, heating or measurement.")
