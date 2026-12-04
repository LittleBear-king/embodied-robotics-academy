"""Reject corrupt synthetic release copies and invalid fictional rosters."""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from check_demo import validate
from lab import SPECS, SCOPE, evaluate


def rejects(action, why):
    try:
        action()
    except ValueError as err:
        if str(err) == why:
            return
        raise
    raise RuntimeError("negative unexpectedly accepted: " + why)


def delete_gallery(text):
    rows = text.splitlines()
    return "\n".join(rows[:1] + rows[2:]) + "\n"


def fill_unknown(text):
    old, new = "H04,G2,audio-gap,X,,0,0\n", "H04,G2,audio-gap,X,0,0,0\n"
    if old not in text:
        raise RuntimeError("mutation not applied")
    return text.replace(old, new, 1)


def duplicate_side(text):
    old, new = "H01,X,Y\n", "H01,X,X\n"
    if old not in text:
        raise RuntimeError("mutation not applied")
    return text.replace(old, new, 1)


def rewrite_digests(path):
    members = sorted(p for p in path.iterdir() if p.name != "SHA256SUMS")
    (path / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in members))


def main():
    approved = Path(__file__).with_name("demo")
    with tempfile.TemporaryDirectory() as raw:
        for index, (name, change, reason) in enumerate((
            ("gallery.csv", delete_gallery, "gallery"),
            ("blind-input.csv", fill_unknown, "replay"),
            ("reveal.csv", duplicate_side, "reveal assignment"),
        )):
            path = Path(raw) / str(index)
            shutil.copytree(approved, path)
            file = path / name
            file.write_text(change(file.read_text()))
            rewrite_digests(path)
            rejects(lambda: validate(path), reason)
    copied = json.loads(json.dumps(SCOPE))
    copied["splits"]["development"].append("G1")
    rejects(lambda: evaluate(SPECS, copied), "split mismatch")
    r = SPECS[0]
    rejects(lambda: evaluate((("H99", *r[1:]), *SPECS[1:]), SCOPE), "roster mismatch")
    rejects(lambda: evaluate(((*r[:3], (True, 1, 0), r[4]), *SPECS[1:]), SCOPE), "evidence type mismatch")
    print("Rejected all six synthetic contract violations at their expected gates.")


if __name__ == "__main__":
    main()
