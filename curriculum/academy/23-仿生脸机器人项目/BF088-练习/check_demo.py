"""Replace named boundaries with witnesses. No real device methods exist."""
import argparse
import ast
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import replay


class Denied(RuntimeError):
    pass


def verify_source():
    tree = ast.parse(Path(replay.__file__).read_text(encoding="utf-8"))
    imports = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports.update(x.name for x in n.names)
        elif isinstance(n, ast.ImportFrom):
            imports.add(n.module)
    if imports != {"json", "sys", "pathlib"}:
        raise ValueError("demo module import contract")


def observe(handler, args, payload, fault=False):
    calls = []
    def hit(label):
        calls.append(label)
        raise Denied(label)
    enum = Mock(side_effect=lambda: hit("enumerate"))
    send = Mock(side_effect=lambda: hit("send"))
    read = Mock(side_effect=OSError("fake read failure") if fault else None, return_value=payload)
    code = None
    state = None
    try:
        state, code = handler(args, read, enum, send)
    except Denied:
        pass
    return dict(state=state, code=code, reads=read.call_count,
                probes=enum.call_count, sends=send.call_count, blocked=calls)


def safe(args, read, enum, send):
    # Existence of sentinels in the harness does not grant them to the replay.
    return replay.run(args, read)


def mutation(op, swallowed=False):
    def mutated(args, read, enum, send):
        try:
            (enum if op == "enumerate" else send)()
        except Denied:
            if not swallowed:
                raise
        return safe(args, read, enum, send)
    return mutated


def route_ok(row, read_count, state, code):
    return (row["blocked"] == [] and row["probes"] == row["sends"] == 0
            and row["reads"] == read_count and row["code"] == code
            and row["state"]["state"] == state)


def check():
    verify_source()
    fixture = replay.FIXTURE.read_bytes()
    cases = (
        ("default", [], fixture, False, 1, "PAPER_ONLY", 0),
        ("explicit", ["--offline"], fixture, False, 1, "PAPER_ONLY", 0),
        ("live_flag", ["--live"], fixture, False, 0, "REFUSED_ROUTE", 2),
        ("wrong_spelling", ["--offlin"], fixture, False, 0, "REFUSED_ROUTE", 2),
        ("mixed", ["--offline", "--live"], fixture, False, 0, "REFUSED_ROUTE", 2),
        ("path_override", ["paper.json"], fixture, False, 0, "REFUSED_ROUTE", 2),
        ("read_error", [], fixture, True, 1, "READ_FAILED", 2),
        ("bad_bytes", [], b"\xff", False, 1, "INVALID_RECORD", 2),
        ("bad_json", [], b"{", False, 1, "INVALID_RECORD", 2),
        ("wrong_schema", [], fixture.replace(b"paper-only-v1", b"other"), False, 1, "INVALID_RECORD", 2),
        ("duplicate_tick", [], fixture.replace(b"[5,1]", b"[2,1]"), False, 1, "INVALID_RECORD", 2),
        ("boolean_value", [], fixture.replace(b"[5,1]", b"[5,true]"), False, 1, "INVALID_RECORD", 2),
        ("extra_route_key", [], fixture.replace(b'{"schema"', b'{"route":"live","schema"'), False, 1, "INVALID_RECORD", 2),
    )
    rows = {}
    for key, args, payload, fault, reads, state, code in cases:
        row = rows[key] = observe(safe, args, payload, fault)
        if not route_ok(row, reads, state, code):
            raise ValueError(key)
    truth = {"state":"PAPER_ONLY","count":3,"span":5,"values":[0,3,1]}
    if rows["default"]["state"] != truth or rows["explicit"]["state"] != truth:
        raise ValueError("fixed manual oracle")
    # Independently observe actual file opening at the Python I/O boundary.
    opens = []
    original = Path.open
    def witnessed(path, mode="r", *a, **kw):
        opens.append((path.name, mode))
        if path != replay.FIXTURE or mode != "rb":
            raise Denied("unexpected data path or mode")
        return original(path, mode, *a, **kw)
    from io import StringIO
    with patch.object(Path, "open", witnessed):
        stream = StringIO()
        if replay.main([], stream) != 0 or json.loads(stream.getvalue()) != truth:
            raise ValueError("entrypoint oracle")
    if opens != [("fixture.json", "rb")]:
        raise ValueError("exact file-read contract")
    mutants = {}
    for key, op, swallowed in [("probe", "enumerate", False),
                               ("write", "send", False),
                               ("swallowed_write", "send", True)]:
        row = mutants[key] = observe(mutation(op, swallowed), [], fixture)
        if route_ok(row, 1, "PAPER_ONLY", 0) or row["blocked"] != [op]:
            raise ValueError("mutation escaped: " + key)
    return dict(kind="BF088-paper-v1", fixture_sha256=hashlib.sha256(fixture).hexdigest(),
                cases=rows, controlled_entry_opens=opens, rejected_mutants=mutants)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", type=Path)
    arg = parser.parse_args()
    payload = json.dumps(check(), sort_keys=True, indent=2) + "\n"
    if arg.new_dir is None:
        print(payload, end="")
    else:
        arg.new_dir.mkdir()
        (arg.new_dir / "report.json").write_text(payload, encoding="utf-8")
