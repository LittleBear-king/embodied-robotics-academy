from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from hashlib import sha256
import sys,json

fixed_source = """import json
counts = {'required': 2, 'retained': 2, 'results': 1}
print(json.dumps(counts, sort_keys=True, separators=(',', ':')))
"""

def replay(home):
    script=home/"fixed_replay.py"
    script.write_text(fixed_source,encoding="utf8")
    out=run([sys.executable,"-I",str(script)],cwd=home,check=True,
            capture_output=True,text=True,encoding="utf8",timeout=5)
    return json.loads(out.stdout),sha256(script.read_bytes()).hexdigest(),out.stderr

with TemporaryDirectory() as d1, TemporaryDirectory() as d2:
    p,q=Path(d1),Path(d2)
    assert p!=q
    a,b=replay(p),replay(q)
assert a==b and a[2]==""
assert a[0]=={"required":2,"retained":2,"results":1}
print("result",a[0],"script_sha256",a[1],"scope","same host / two isolated processes")
print("PASS working-directory independence for this known synthetic source")
