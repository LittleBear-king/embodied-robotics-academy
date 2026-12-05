"""Independent implementation B: inspect all grid cells using direct membership."""
import argparse
import itertools
import json
from pathlib import Path

def solve(n, rows):
    labels=[]
    for row in rows:
        name, lane, first, stop=row
        if name in labels:
            return dict(status="rejected",reason="duplicate_identity")
        if lane!="L" and lane!="R":
            return dict(status="rejected",reason="unknown_lane")
        if first<0 or stop>n or stop<first:
            return dict(status="rejected",reason="out_of_window")
        labels.append(name)
    take=[{pid for pid,_,a,b in rows if i in range(a,b)} for i in range(n)]
    membership={pid:lane for pid,lane,_,_ in rows}
    left={i for i,cell in enumerate(take) if any(membership[p]=="L" for p in cell)}
    right={i for i,cell in enumerate(take) if any(membership[p]=="R" for p in cell)}
    peak=max(map(len,take))
    def compress(points):
        result=[]
        for _, items in itertools.groupby(enumerate(sorted(points)),lambda p:p[1]-p[0]):
            seq=[i for _,i in items]
            result.append([seq[0],seq[-1]+1])
        return result
    both=left.intersection(right)
    union=left.union(right)
    return dict(status="ok",left_union=len(left),right_union=len(right),intersection=len(both),
                union=len(union),blank=sum(not x for x in take),record_cells=sum(map(len,take)),
                peak_records=peak,intersection_ranges=compress(both),
                peak_ranges=compress({i for i,x in enumerate(take) if len(x)==peak}))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--new-dir",required=True,type=Path)
    dest=ap.parse_args().new_dir
    data=json.loads(Path(__file__).with_name("fixtures.json").read_bytes())
    n=data["horizon"]
    rows={name:solve(n,records) for name,records in data["cases"].items()}
    dest.mkdir()
    (dest/"report.json").write_bytes((json.dumps(dict(scope="fictional_half_open_cells",horizon=n,
                                                 cases=rows),indent=2,sort_keys=True)+"\n").encode("utf-8"))

if __name__=="__main__":
    main()
