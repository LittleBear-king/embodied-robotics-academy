from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

expected={"input.fixture":b"alpha=6\n","config.fixture":b"mode=toy\n"}
allowed=frozenset(expected)
def fg(b):
    return (len(b),sha256(b).hexdigest())

def inspect(base,manifest):
    if set(manifest)!=allowed:
        raise ValueError("manifest is not the fixed lesson set")
    result={}
    for name,ident in sorted(manifest.items()):
        p=base/name
        if p.is_symlink():
            result[name]="unsupported-link"
        elif not p.is_file():
            result[name]="missing"
        else:
            result[name]="matched" if fg(p.read_bytes())==ident else "mismatch"
    return result

manifest={k:fg(v) for k,v in expected.items()}
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    for k,v in expected.items(): (root/k).write_bytes(v)
    assert set(inspect(root,manifest).values())=={"matched"}
    (root/"input.fixture").write_bytes(b"alpha=7\n")
    (root/"config.fixture").unlink()
    faults=inspect(root,manifest)
    assert faults=={"input.fixture":"mismatch","config.fixture":"missing"}
    try:
        inspect(root,dict(manifest,other="unknown"))
    except ValueError:
        pass
    else:
        raise AssertionError("unknown manifest scope")
print("synthetic manifest",manifest)
print("readback faults",faults)
print("PASS verified owned fixtures and rejected incomplete packages")
