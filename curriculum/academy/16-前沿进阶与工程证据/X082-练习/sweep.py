"""Independent implementation A: partition at event boundaries and integrate."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path

def solve(n, rows):
    deltas=defaultdict(lambda: [0,0])
    names=set()
    raw=0
    for name,side,a,b in rows:
        if name in names:
            return {"status":"rejected","reason":"duplicate_identity"}
        names.add(name)
        if side not in ("L","R"):
            return {"status":"rejected","reason":"unknown_lane"}
        if not 0<=a<=b<=n:
            return {"status":"rejected","reason":"out_of_window"}
        k=0 if side=="L" else 1
        deltas[a][k]+=1
        deltas[b][k]-=1
        raw+=b-a
    boundaries=sorted({0,n}|set(deltas))
    counts=[0,0]
    left=right=both=union=0
    overlap_ranges=[]
    peak=-1
    peak_ranges=[]
    def extend(sequence,a,b):
        if sequence and sequence[-1][1]==a:
            sequence[-1][1]=b
        else:
            sequence.append([a,b])
    for a,b in zip(boundaries,boundaries[1:]):
        for k in (0,1):
            counts[k]+=deltas[a][k]
        l,r=counts
        if l:
            left+=b-a
        if r:
            right+=b-a
        if l and r:
            both+=b-a
            extend(overlap_ranges,a,b)
        if l or r:
            union+=b-a
        total=l+r
        if total>peak:
            peak=total
            peak_ranges=[]
        if total==peak:
            extend(peak_ranges,a,b)
    return {"status":"ok","left_union":left,"right_union":right,"intersection":both,
            "union":union,"blank":n-union,"record_cells":raw,"peak_records":peak,
            "intersection_ranges":overlap_ranges,"peak_ranges":peak_ranges}

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir",type=Path,required=True)
    args=parser.parse_args()
    fixture=json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
    n=fixture["horizon"]
    out={"scope":"fictional_half_open_cells","horizon":n,
         "cases":{k:solve(n,v) for k,v in fixture["cases"].items()}}
    args.new_dir.mkdir()
    (args.new_dir/"report.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
