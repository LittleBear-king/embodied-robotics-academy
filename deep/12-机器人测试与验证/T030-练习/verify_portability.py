"""Copy trusted teaching files to an isolated directory and verify one-click replay."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE=Path(__file__).resolve().parent
EXPECTED_HASH="7061d57ea5da3864c4cf6ecd1d987a4e04e8b46f1e772a35e1940037170c9bea"


def invoke(root, cwd, *args):
    return subprocess.run([sys.executable,"-IB",str(root/"runner.py"),*args],
                          cwd=cwd,text=True,capture_output=True,timeout=20)


def must_succeed(result):
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout


def main():
    with tempfile.TemporaryDirectory(prefix="T030 portable ") as d:
        work=Path(d)
        dest=work/"moved fixture"
        dest.mkdir()
        for name in ("runner.py","fixture.json"):
            shutil.copyfile(BASE/name,dest/name)
        origin=must_succeed(invoke(BASE,work,"--json"))
        relocated=must_succeed(invoke(dest,work,"--json"))
        assert origin==relocated
        expected=json.loads(relocated)
        assert expected["identity"]["digest"]==EXPECTED_HASH
        assert len(expected["paths"]["nominal"])==4
        assert expected["paths"]["first_difference"]==[1,["x","cancelled",None],["ack","granted","preview-intent"]]
        assert expected["tolerance"]=={"outside":["outside",1,-2],"within":None}
        assert expected["random"]["isolated"] is True and expected["random"]["leak_detected"] is True
        must_succeed(invoke(dest,work))
        inp=dest/"fixture.json"
        raw=inp.read_bytes()
        inp.write_bytes(raw+b"\n")
        changed=json.loads(must_succeed(invoke(dest,work,"--json")))
        assert changed["identity"]["digest"]!=EXPECTED_HASH
        assert all(changed[k]==expected[k] for k in ("paths","tolerance","random"))
        inp.write_bytes(raw.replace(b'duck-fixture/1',b'duck-fixture/9'))
        err=invoke(dest,work,"--json")
        assert err.returncode and "incompatible fixture contract" in err.stderr
        inp.write_bytes(raw)
        assert must_succeed(invoke(dest,work,"--json"))==origin
        print("PASS: relocated output, unit tests, identity drift and incompatible contract refusal")
        print(f"sha256 {EXPECTED_HASH}")
        print("first difference: row 1 | numeric boundary included | unrelated stream isolated")


if __name__=="__main__":
    main()
