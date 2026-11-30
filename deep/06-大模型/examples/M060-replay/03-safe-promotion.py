import json,os
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path

expected={"revision":"lesson-r2","status":"reviewed","value":6}

def promote(root, raw):
    active=root/"active.fixture"
    staging=root/"only_lesson_candidate.tmp"
    staging.write_bytes(raw)
    try:
        try:
            got=json.loads(staging.read_text(encoding="utf8"))
        except ValueError:
            return "rejected-format"
        if type(got)is not dict or got!=expected or type(got["value"]) is not int:
            return "rejected-contract"
        os.replace(staging,active)
        return "promoted"
    finally:
        if staging.exists():
            staging.unlink()

digest=lambda b:sha256(b).hexdigest()
with TemporaryDirectory() as td:
    root=Path(td)
    active=root/"active.fixture"
    previous=b'{"revision":"lesson-r1","value":5}\n'
    active.write_bytes(previous)
    before=digest(active.read_bytes())
    assert promote(root,b'{')=="rejected-format"
    assert promote(root,json.dumps(dict(expected,value=True)).encode())=="rejected-contract"
    assert promote(root,json.dumps(dict(expected,value=6.0)).encode())=="rejected-contract"
    assert active.read_bytes()==previous and digest(active.read_bytes())==before
    assert not (root/"only_lesson_candidate.tmp").exists()
    assert promote(root,json.dumps(expected).encode())=="promoted"
    assert json.loads(active.read_text())==expected
    after=digest(active.read_bytes())
    assert before!=after
print("baseline after rejected candidates",before,"accepted replacement",after)
print("PASS old artifact preserved on failure; valid candidate can follow")
