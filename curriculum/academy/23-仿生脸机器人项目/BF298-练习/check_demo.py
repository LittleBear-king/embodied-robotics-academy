"""Independent arithmetic and rejection replay. Uses disposable synthetic copies."""
import csv,hashlib,io,shutil,subprocess,sys,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=HERE/"bundle"
FILES=("events.csv","protocol.txt","metrics.reference.csv")
EXPECTED=b"edge,planned,resolved,unknown,signed_mean,min,max\nclose,3,2,1,5/2,-5,10\nrelease,3,3,0,-1/3,-4,3\n"
def rewrite(folder):
    value="".join(f"{hashlib.sha256((folder/name).read_bytes()).hexdigest()}  {name}\n" for name in FILES)
    (folder/"SHA256SUMS").write_bytes(value.encode("ascii"))
def call(root,bundle,new,expected,code=0,opt=False):
    cmd=[sys.executable]+(["-O"] if opt else [])+[str(HERE/"lab.py"),"--bundle",str(bundle),"--new-dir",str(new)]
    p=subprocess.run(cmd,cwd=root,text=True,capture_output=True)
    if p.returncode!=code or expected not in (p.stdout+p.stderr):
        raise RuntimeError((cmd,p.returncode,p.stdout,p.stderr))
    return p
def main():
    source=list(csv.DictReader(io.StringIO((BASE/"events.csv").read_text(encoding="utf-8"))))
    offsets={row["id"]:int(row["mouth"])-int(row["audio"]) if row["mouth"] else None for row in source}
    if offsets!={"C1":10,"C2":-5,"C3":None,"R1":3,"R2":0,"R3":-4}: raise RuntimeError(offsets)
    if (BASE/FILES[-1]).read_bytes()!=EXPECTED: raise RuntimeError("hand-expected metric")
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        copy=root/"copied"
        shutil.copytree(BASE,copy)
        out=root/"one"
        call(root,copy,out,"verified metrics")
        call(root,copy,root/"two","verified metrics",opt=True)
        if (out/"metrics.csv").read_bytes()!=EXPECTED or (root/"two"/"metrics.csv").read_bytes()!=EXPECTED:
            raise RuntimeError("cross-mode bytes")
        call(root,copy,out,"FileExistsError",code=1)
        if (out/"metrics.csv").read_bytes()!=EXPECTED: raise RuntimeError("overwritten")
        for i,(fname,old,new,rehashed,code) in enumerate((
            ("events.csv",b"100,110",b"100,111",False,"manifest_mismatch"),
            ("protocol.txt",b"mouth-audio",b"audio-mouth",True,"protocol_mismatch"),
            ("metrics.reference.csv",b"5/2",b"3",True,"metrics_mismatch"),
            ("events.csv",b"C3,close",b"C2,close",True,"input_identity"),
        )):
            mutated=root/f"copy{i}"
            shutil.copytree(BASE,mutated)
            target=mutated/fname
            target.write_bytes(target.read_bytes().replace(old,new,1))
            if rehashed: rewrite(mutated)
            reject=root/f"reject{i}"
            call(root,mutated,reject,code,code=2)
            if reject.exists(): raise RuntimeError("wrote rejected report")
    print("independent six offsets; ordinary and optimized copies identical; four rejected copies and no overwrite")
if __name__=="__main__": main()
