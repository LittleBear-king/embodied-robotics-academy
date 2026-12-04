"""In-memory fictional archive; no files, signatures, or access controls."""
from dataclasses import dataclass
from hashlib import sha256
import json

RULE="count-v1"
IDS=("01","02","03")
STATES=("ok","bad","unknown")

@dataclass(frozen=True)
class Row:
    uid: str
    state: str

@dataclass(frozen=True)
class Packet:
    rule: str
    rows: tuple
    fingerprint: str
    reported: tuple

def pack(records):
    rows=tuple(sorted(records,key=lambda row: row.uid))
    if tuple(row.uid for row in rows)!=IDS or any(r.state not in STATES for r in rows):
        raise ValueError("wrong membership or state")
    payload=json.dumps([RULE,[[r.uid,r.state] for r in rows]],
                       ensure_ascii=True,separators=(",",":")).encode("ascii")
    counts=tuple(sum(r.state==s for r in rows) for s in STATES)+(len(rows),)
    return Packet(RULE,rows,sha256(payload).hexdigest(),counts)

def reopen(packet):
    derived=pack(packet.rows)
    if (packet.rule,packet.fingerprint,packet.reported)!=(
        derived.rule,derived.fingerprint,derived.reported):
        raise ValueError("archive does not match claimed content")
    return derived.reported
