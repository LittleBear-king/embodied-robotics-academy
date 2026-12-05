import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

PIN=(
("Y031","neighbor.py","eed5fe7e034b0e3ba712ad3ff5a9d8247aee9fa823c9bd666627d8f6d28b5461"),
("Y032","clone.py","f12c908ad139143a15e4855ad313a1b8bb71b38440635b0abf0ebe3f81e76883"),
("Y033","holdout.py","a37c3041366611093dd41e8f677f47c54089d38bbe079242be8a310af73381f4"),
("Y035","history.py","7df7d6e1e6d557857a7d068a85b93198f889ef7362a17338f9d9ec92ffdafa8c"),
("Y039","corrections.py","c52ec1bc61597aa2a283bd550a4ef799005ec0682a40b997f95ee87224a1a35f"),
)

def main():
    parser=argparse.ArgumentParser(description="Replay five pinned paper exercises only.")
    parser.add_argument("--route-dir",type=Path,default=Path(__file__).resolve().parents[1],
                        help="directory with the accepted sibling exercise folders")
    root=parser.parse_args().route_dir.resolve()
    frozen=[]
    for lesson,entry,expected in PIN:
        p=root/(lesson+"-练习")/entry
        if p.resolve()!=p or not p.is_file():
            raise SystemExit(f"Missing or redirected approved exercise: {lesson}")
        blob=p.read_bytes()
        if sha256(blob).hexdigest()!=expected:
            raise SystemExit(f"Hash mismatch, no exercise run: {lesson}")
        frozen.append((lesson,blob))
    for lesson,blob in frozen:
        a,b=(subprocess.run((sys.executable,opt,"-"),input=blob,capture_output=True,
                            check=True,timeout=30).stdout for opt in ("-IB","-IOB"))
        if not a or a!=b:
            raise SystemExit(f"empty or inconsistent output: {lesson}")
        print(f"{lesson}: pinned bytes; normal and optimized outputs agree")

if __name__=="__main__":
    main()
