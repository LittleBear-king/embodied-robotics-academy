"""Offline paper replay with exact-byte SHA-256 manifest and deterministic metrics."""
import argparse,csv,hashlib,io
from fractions import Fraction as F
from pathlib import Path

SCHEMA=b"paper-replay-v1\ninput=events.csv\noffset=mouth-audio\nmissing=exclude-from-offset-only\noutput=metrics.csv\n"
KEYS={"C1":"close","C2":"close","C3":"close","R1":"release","R2":"release","R3":"release"}
PATHS=("events.csv","protocol.txt","metrics.reference.csv")
def sha(b): return hashlib.sha256(b).hexdigest()
def metrics(blob):
    rows=csv.reader(io.StringIO(blob.decode("utf-8"),newline=""))
    if next(rows,[])!=["id","edge","audio","mouth"]: raise ValueError("input_header")
    data={"close":[],"release":[]}
    seen=set()
    for key,edge,audio,mouth in rows:
        if key in seen or KEYS.get(key)!=edge: raise ValueError("input_identity")
        seen.add(key)
        data[edge].append(int(mouth)-int(audio) if mouth else None)
    if seen!=KEYS.keys(): raise ValueError("input_coverage")
    s=io.StringIO(newline="")
    writer=csv.writer(s,lineterminator="\n")
    writer.writerow(("edge","planned","resolved","unknown","signed_mean","min","max"))
    for edge in ("close","release"):
        vals=data[edge]; known=[x for x in vals if x is not None]
        writer.writerow((edge,len(vals),len(known),vals.count(None),
             F(sum(known),len(known)) if known else None,min(known) if known else None,max(known) if known else None))
    return s.getvalue().encode("utf-8")
def verify(folder):
    payload={name:(folder/name).read_bytes() for name in PATHS}
    expected="".join(f"{sha(payload[k])}  {k}\n" for k in PATHS).encode("ascii")
    if (folder/"SHA256SUMS").read_bytes()!=expected: raise ValueError("manifest_mismatch")
    if payload["protocol.txt"]!=SCHEMA: raise ValueError("protocol_mismatch")
    rebuilt=metrics(payload["events.csv"])
    if rebuilt!=payload["metrics.reference.csv"]: raise ValueError("metrics_mismatch")
    return rebuilt
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle",type=Path,default=Path(__file__).resolve().parent/"bundle")
    parser.add_argument("--new-dir",type=Path)
    args=parser.parse_args()
    try:
        data=verify(args.bundle)
    except (ValueError,OSError,UnicodeError,csv.Error) as e:
        print(f"rejected:{e}")
        raise SystemExit(2)
    if args.new_dir:
        args.new_dir.mkdir()
        with (args.new_dir/"metrics.csv").open("xb") as f: f.write(data)
    print("verified metrics sha256="+sha(data))
if __name__=="__main__": main()
