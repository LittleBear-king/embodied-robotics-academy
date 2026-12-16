"""In-memory fictional laboratory document packets, not actual submission."""
from dataclasses import dataclass, replace
from hashlib import sha256
import sqlite3


@dataclass(frozen=True)
class Paper:
    ident: str
    role: str
    edition: str
    publication: str
    content: bytes
    recorded_digest: str
    references: tuple[tuple[str, str], ...] = ()


def record(ident, role, content, refs=(), publication="sim-share"):
    return Paper(ident, role, "demo-v1", publication, content,
                 sha256(content).hexdigest(), refs)


PACKET = (
    record("index", "index", b"Invented index.", (("scope", "demo-v1"), ("capture", "demo-v1"))),
    record("scope", "scope", b"Fictional paper-only scope."),
    record("capture", "record", b"No physical result, only paper exercise.", (("scope", "demo-v1"),)),
)
ROOT = "index"
NECESSARY = {"index", "scope", "record"}


def ensure(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def problems_for(packet):
    causes = set()
    ids = [p.ident for p in packet]
    if len(ids) != len(set(ids)):
        return {"DUPLICATE_ID"}
    m = {p.ident: p for p in packet}
    if ROOT not in m or m[ROOT].role != "index":
        causes.add("MISSING_INDEX")
    if any(p.publication != "sim-share" for p in packet):
        causes.add("AUDIENCE_BLOCK")
    if any(sha256(p.content).hexdigest() != p.recorded_digest for p in packet):
        causes.add("DIGEST_MISMATCH")
    adj = {}
    for p in packet:
        edges = []
        for target, edition in p.references:
            if target not in m:
                causes.add("MISSING_REFERENCE")
            elif m[target].edition != edition:
                causes.add("WRONG_REFERENCE_EDITION")
            else:
                edges.append(target)
        adj[p.ident] = edges
    seen = set()
    remain = [ROOT] if ROOT in m else []
    while remain:
        at = remain.pop()
        if at not in seen:
            seen.add(at)
            remain.extend(adj[at])
    if set(m) - seen:
        causes.add("UNLINKED_DOCUMENT")
    if not NECESSARY <= {m[k].role for k in seen}:
        causes.add("REQUIRED_REACHABLE_ROLE_MISSING")
    return causes


def sql_problems(packet):
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
          CREATE TABLE papers(id,role,edition,audience,has_digest);
          CREATE TABLE refs(origin,target,target_edition);
        """)
        db.executemany("INSERT INTO papers VALUES (?,?,?,?,?)",
                       ((p.ident, p.role, p.edition, p.publication,
                         sha256(p.content).hexdigest() == p.recorded_digest) for p in packet))
        db.executemany("INSERT INTO refs VALUES (?,?,?)",
                       ((p.ident, r, e) for p in packet for r, e in p.references))
        if db.execute("SELECT id FROM papers GROUP BY id HAVING COUNT(*) > 1").fetchone():
            return {"DUPLICATE_ID"}
        checks = {
            "MISSING_INDEX": "SELECT NOT EXISTS (SELECT 1 FROM papers WHERE id='index' AND role='index')",
            "AUDIENCE_BLOCK": "SELECT EXISTS (SELECT 1 FROM papers WHERE audience<>'sim-share')",
            "DIGEST_MISMATCH": "SELECT EXISTS (SELECT 1 FROM papers WHERE has_digest=0)",
            "MISSING_REFERENCE": """SELECT EXISTS(SELECT 1 FROM refs AS r
                          LEFT JOIN papers AS p ON p.id=r.target WHERE p.id IS NULL)""",
            "WRONG_REFERENCE_EDITION": """SELECT EXISTS(SELECT 1 FROM refs AS r
                          JOIN papers AS p ON p.id=r.target WHERE p.edition<>r.target_edition)""",
        }
        causes = {k for k, q in checks.items() if db.execute(q).fetchone()[0]}
        reached = db.execute("""
          WITH RECURSIVE linked(id) AS (
            SELECT id FROM papers WHERE id='index'
            UNION
            SELECT r.target FROM linked JOIN refs AS r ON r.origin=linked.id
                 JOIN papers AS p ON p.id=r.target AND p.edition=r.target_edition
          )
          SELECT p.id,p.role,EXISTS(SELECT 1 FROM linked WHERE id=p.id) FROM papers AS p
        """).fetchall()
        if any(not is_linked for _, _, is_linked in reached):
            causes.add("UNLINKED_DOCUMENT")
        if not NECESSARY <= {role for _, role, linked in reached if linked}:
            causes.add("REQUIRED_REACHABLE_ROLE_MISSING")
        return causes


a, b, c = PACKET
CASES = (
    ("complete-paper", PACKET, set()),
    ("changed-bytes", (a, b, replace(c, content=c.content+b"!")), {"DIGEST_MISMATCH"}),
    ("wrong-linked-edition", (a, b, replace(c, edition="demo-v2")),
     {"WRONG_REFERENCE_EDITION", "UNLINKED_DOCUMENT", "REQUIRED_REACHABLE_ROLE_MISSING"}),
    ("missing-record", (a, b), {"MISSING_REFERENCE", "REQUIRED_REACHABLE_ROLE_MISSING"}),
    ("wrong-audience", (a, b, replace(c, publication="owner-only")), {"AUDIENCE_BLOCK"}),
    ("duplicate-id", PACKET + (c,), {"DUPLICATE_ID"}),
    ("unlinked-extra", PACKET + (record("bonus", "extra", b"Not linked."),), {"UNLINKED_DOCUMENT"}),
    ("benign-paper-cycle", (a, replace(b, references=(("capture", "demo-v1"),)), c), set()),
)
for label, packet, expected in CASES:
    py, sql = problems_for(packet), sql_problems(packet)
    ensure(py == sql == expected, label + " diagnostic divergence")
    result = ",".join(sorted(py)) if py else "PASS_PAPER_PRECHECK_ONLY"
    print(f"{label}: {result}")
