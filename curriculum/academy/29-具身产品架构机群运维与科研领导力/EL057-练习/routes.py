import csv
import json

from itertools import groupby
from pathlib import Path

ROLES = {'propose':'author','review':'reviewer','approve':'authority'}


def table(file, expected):
    with Path(__file__).with_name(file).open(newline='',encoding='utf-8') as f:
        rows = list(csv.reader(f))
    if not rows or rows[0] != expected or any(len(r)!=len(expected) or any(not x for x in r) for r in rows[1:]):
        raise ValueError('fixture schema')
    return rows[1:]


def subsets(rows,ticket):
    return [r for r in rows if r[0]==ticket]


def paper(rows,key):
    t,scope,manifest=key
    parts={}
    for r in subsets(rows,t):
        parts.setdefault(r[1],set()).add(r)
    if any(len(a)>1 for a in parts.values()):
        return ('conflict-hold',0)
    events=[next(iter(x)) for x in parts.values()]
    def selected(kind):
        return [(r[2],r[4],r[1]) for r in events if r[3]==kind and r[5]==ROLES[kind]
                and r[6:]==(scope,manifest)]
    p=selected('propose')
    rev,app=selected('review'), selected('approve')
    pairs=[(a,b) for a in p for b in rev if a[0]<b[0] and a[1]!=b[1]]
    good={c[2] for a,b in pairs for c in app if b[0]<c[0] and c[1] not in (a[1],b[1])}
    if good:
        return ('paper-approval-recorded',len(good))
    return (('await-valid-approval' if pairs else 'await-independent-review' if p else 'await-proposal'),0)


def ordered_scan(rows, key):
    ticket, scope, manifest = key
    unique = set(subsets(rows, ticket))
    if len({row[1] for row in unique}) != len(unique):
        return ("conflict-hold", 0)
    valid = sorted((r for r in unique
                    if r[5] == ROLES[r[3]] and r[6:] == (scope, manifest)),
                   key=lambda r: r[2])
    proposers, pairs, ends = set(), set(), set()
    for _, step in groupby(valid, key=lambda r: r[2]):
        new_proposers, new_pairs = set(), set()
        for row in step:
            actor = row[4]
            if row[3] == "propose":
                new_proposers.add(actor)
            elif row[3] == "review":
                new_pairs.update((p, actor) for p in proposers if p != actor)
            elif any(actor not in pair for pair in pairs):
                ends.add(row[1])
        proposers.update(new_proposers)
        pairs.update(new_pairs)
    if ends:
        return ("paper-approval-recorded", len(ends))
    if pairs:
        return ("await-valid-approval", 0)
    return ("await-independent-review" if proposers else "await-proposal", 0)


def need(cond,msg):
    if not cond:
        raise RuntimeError(msg)


def main():
    tickets=table('tickets.csv',['ticket','scope','manifest'])
    r0=table('receipts.csv',['ticket','event','step','kind','actor','role','scope','manifest'])
    rows=[(r[0],r[1],int(r[2]),*r[3:]) for r in r0]
    need(len({k[0] for k in tickets})==len(tickets), 'ticket identity')
    need(all(0<r[2]<=1000000 and r[3] in ROLES and r[0] in {k[0] for k in tickets} for r in rows),'row scope')
    expected={'good':('paper-approval-recorded',1),'missing':('await-independent-review',0),
              'reused':('await-independent-review',0),'early':('await-valid-approval',0),
              'wrong_manifest':('await-valid-approval',0),'same_id_conflict':('conflict-hold',0),
              'different_scope':('await-valid-approval',0)}
    out={k[0]:paper(rows,k) for k in tickets}
    need(out==expected=={k[0]:ordered_scan(rows,k) for k in tickets},'independent rubric')
    need(out=={k[0]:ordered_scan(rows[::-1]+rows,k) for k in tickets},'idempotent replay')
    key = ("Q", "S", "R")
    def receipt(event, step, kind, actor, role):
        return ("Q", event, step, kind, actor, role, "S", "R")
    a = receipt("a", 1, "propose", "x", "author")
    b = receipt("b", 2, "review", "y", "reviewer")
    c = receipt("c", 2, "approve", "z", "authority")
    d = receipt("d", 3, "approve", "z", "authority")
    e = receipt("e", 1, "propose", "w", "author")
    f = receipt("f", 4, "approve", "v", "authority")
    for toy, gold in [
        ([], ("await-proposal", 0)),
        ([a, b, c], ("await-valid-approval", 0)),
        ([a, b, d, e], ("paper-approval-recorded", 1)),
        ([a, b, d, e, f, f], ("paper-approval-recorded", 2)),
    ]:
        need(paper(toy, key) == ordered_scan(toy, key) ==
             ordered_scan(toy[::-1], key) == gold, "boundary and multiplicity witness")
    print(json.dumps({'synthetic':True,'execution_connected':False,
                      'real_approval_or_restore':False,'tickets':out},sort_keys=True))


if __name__=='__main__':
    main()
