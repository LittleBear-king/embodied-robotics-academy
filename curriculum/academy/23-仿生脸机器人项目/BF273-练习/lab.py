"""Virtual jaw lease: only synthetic operations, no clocks or devices."""
import argparse
import csv
from pathlib import Path

# Tick, operation, owner, token, abstract value.
CASES = {
    "overlap": [(0,"get","speech",0,3),(0,"get","expression",0,4),
                (1,"put","expression",1,8),(2,"put","speech",1,6),
                (3,"get","expression",0,2),(3,"put","speech",1,7),
                (3,"put","expression",2,9),(5,"observe","",0,0)],
    "handoff": [(2,"get","speech",0,4),(3,"release","speech",1,0),
                (3,"get","speech",0,2),(3,"put","speech",1,4),
                (4,"release","speech",1,0),(4,"put","speech",2,5),
                (7,"observe","",0,0)],
    "gap": [(1,"get","expression",0,4),(2,"put","expression",1,3),
            (11,"observe","",0,0),(12,"put","expression",1,4)],
    "no_evidence": [(1,"get","expression",0,4),(2,"put","expression",1,3)],
    "same_tick_reversed": [(0,"get","expression",0,2),(0,"get","speech",0,3),
                           (2,"get","speech",0,2),(2,"put","speech",2,7)],
    "wrong_release": [(0,"get","speech",0,3),(1,"release","expression",1,0),
                      (1,"put","speech",1,2),(3,"release","speech",1,0)],
    "duplicate_request": [(0,"get","speech",0,2),(1,"get","speech",0,5),
                          (2,"put","speech",1,4),(2,"observe","",0,0)],
    "regression": [(4,"get","speech",0,3),(3,"put","speech",1,6),
                   (5,"put","speech",1,7),(7,"observe","",0,0)],
}
EXPECTED = {
 "overlap": ("grant","busy","wrong_holder","adopt","grant","wrong_holder","adopt","observed"),
 "handoff": ("grant","released","grant","wrong_holder","wrong_holder","adopt","observed"),
 "gap": ("grant","adopt","observed","no_lease"),
 "no_evidence": ("grant","adopt"),
 "same_tick_reversed": ("grant","busy","grant","adopt"),
 "wrong_release": ("grant","wrong_holder","adopt","no_lease"),
 "duplicate_request": ("grant","busy","no_lease","observed"),
 "regression": ("grant","time_regressed","adopt","observed"),
}
EXPIRIES = {
 "overlap": [(3,3,"speech",1),(5,5,"expression",2)],
 "handoff": [(5,7,"speech",2)], "gap": [(5,11,"expression",1)],
 "no_evidence": [], "same_tick_reversed": [(2,2,"expression",1)],
 "wrong_release": [(3,3,"speech",1)],
 "duplicate_request": [(2,2,"speech",1)], "regression": [(7,7,"speech",1)],
}

def replay(events):
    lease = None
    clock = -1
    serial = 0
    for index, (t, op, actor, token, value) in enumerate(events):
        expiry = None
        if t < clock:
            status = "time_regressed"
        else:
            clock = t
            if lease and t >= lease[2]:
                who, identity, until = lease
                expiry = (until, t, who, identity)
                lease = None
            if op == "observe":
                status = "observed"
            elif op == "get":
                if lease:
                    status = "busy"
                else:
                    serial += 1
                    lease = (actor, serial, t + value)
                    status = "grant"
            elif not lease:
                status = "no_lease"
            elif lease[:2] != (actor, token):
                status = "wrong_holder"
            elif op == "put":
                status = "adopt"
            else:
                status = "released"
                lease = None
        after = lease if lease else ("", "", "")
        yield (index,t,op,actor,token,value,status,*after), expiry

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir", type=Path)
    out = parser.parse_args().new_dir
    actions, releases, baseline = [], [], []
    for case, sequence in CASES.items():
        history = list(replay(sequence))
        if tuple(row[6] for row, _ in history) != EXPECTED[case]:
            raise RuntimeError(case)
        if [x for _, x in history if x] != EXPIRIES[case]:
            raise RuntimeError(case)
        for row, expiry in history:
            actions.append((case,*row))
            if expiry:
                releases.append((case,row[0],*expiry))
            if row[2] == "put":
                baseline.append((case,row[0],row[4],row[5],row[6],"adopt"))
    if out:
        out.mkdir()
        for name, headers, data in (
            ("actions", "case,index,tick,op,actor,input_token,value,status,holder,active_token,until", actions),
            ("expiry", "case,index,effective_tick,observed_tick,holder,token", releases),
            ("baseline", "case,index,token,value,lease_result,blind_result", baseline),
        ):
            with (out / (name+".csv")).open("x", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(headers.split(","))
                w.writerows(data)
    print(f"{len(CASES)} cases; {len(actions)} inputs; {len(releases)} expiries; "
          f"{sum(r[4]!='adopt' for r in baseline)} blind-write errors")

if __name__ == "__main__":
    main()
