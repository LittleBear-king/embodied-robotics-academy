"""Independent expected ages via hand-entered vectors; no import of the generator."""
import csv
import sys
from collections import Counter
from pathlib import Path

EXPECTED = {
    "early-normal": ((3,7,4,7),(7,11,8,11),(11,15,12,15)),
    "early-slow": ((3,7,4,7),(7,16,8,16),(16,20,17,20)),
    "late-slow": ((3,7,4,7),(11,20,12,20),(7,11,8,11)),
    "early-miss": ((3,7,4,7),(7,16,None,None),(16,20,17,20)),
}

def ensure(cond, msg):
    if not cond:
        raise ValueError(msg)

def check(d):
    def read(name):
        with (d / (name+".csv")).open(newline="") as stream:
            return list(csv.DictReader(stream))
    rows = read("phases")
    ensure(len(rows)==36,"planned count")
    inputs = {(m,t,n) for m in EXPECTED for t in (12,16,20) for n in "ABC"}
    ensure({(r["case"],int(r["horizon"]),r["channel"]) for r in rows} == inputs,"planned identities")
    hist = Counter()
    seen = lambda val: "" if val is None else str(val)
    for r in rows:
        m,t,n = r["case"],int(r["horizon"]),r["channel"]
        a,b,c,e = EXPECTED[m]["ABC".index(n)]
        end = max(cell[1] for cell in EXPECTED[m])
        ensure((r["start"],r["end"],r["sample"],r["adopt"],r["release"]) == tuple(map(seen,(a,b,c,e,end))), "anchor")
        if c is None:
            state,age,resident = "missing","",""
        elif t not in range(e,21):
            state,age,resident = "not-visible","",""
        else:
            age,resident = str(t-c),str(t-e)
            state = "fresh" if t in range(c,c+9) else "stale"
        ensure((r["state"],r["age"],r["resident"]) == (state,age,resident),"age")
        hist[m,n,state,age] += 1
    data = read("histogram")
    got = {(r["case"],r["channel"],r["state"],r["age"]):int(r["count"]) for r in data}
    ensure(len(got) == len(data) and got == hist,"histogram")
    text = (d / "histogram.txt").read_text().splitlines()
    expected_text = [f"{m:13} {n} {s:11} {a or '?':>2} {'#' * count}" for (m,n,s,a),count in sorted(hist.items(), key=lambda kv:(kv[0][:3], int(kv[0][3] or -1)))]
    ensure(text[1:] == expected_text and sum(hist.values()) == 36,"text histogram")

if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo"))
    print("Independent BF023: 36 planned rows, witnessed anchors and bars match.")
