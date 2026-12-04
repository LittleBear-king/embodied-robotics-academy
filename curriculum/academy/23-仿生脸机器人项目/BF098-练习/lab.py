"""Offline teaching ledger. All sources and grants are fictional, no PII."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

CUE = ((0,0),(2,4),(4,1),(6,0))
GRAPH = {
    "abstract-svg":("paper-cues","paper-geometry"),
    "paper-cues":(), "paper-geometry":(),
    "specimen-cut":("fiction-shot",), "fiction-shot":(),
    "mixed-cut":("fiction-shot","fiction-score"), "fiction-score":(),
    "lost-origin":("unknown-parent",),
    "cycle-a":("cycle-b",), "cycle-b":("cycle-a",),
}

def grant(source,purpose,audience,channel,start,end,withdrawn=None):
    return dict(source=source,purpose=purpose,audience=audience,channel=channel,
                start=start,end=end,withdrawn=withdrawn)

A=grant("paper-cues","lesson-replay","local-learner","svg",0,30)
B=grant("paper-geometry","lesson-replay","local-learner","svg",0,30)
F=grant("fiction-shot","internal-review","lab-only","video",1,10,7)
G=grant("fiction-score","internal-review","lab-only","video",1,10)
GRANTS=(A,B,F,G)


def terminals(asset):
    found=set()
    def descend(node,trail):
        if node in trail:
            raise ValueError("CYCLE")
        if node not in GRAPH:
            raise ValueError("UNKNOWN_ORIGIN")
        if not GRAPH[node]:
            found.add(node)
        for parent in GRAPH[node]:
            descend(parent,trail+(node,))
    descend(asset,())
    return sorted(found)


def request(asset,purpose,audience,channel,day,grants=GRANTS):
    if type(day) is not int or day<0:
        return dict(state="UNKNOWN_TIME")
    try:
        sources=terminals(asset)
    except ValueError as exc:
        return dict(state=str(exc))
    evidence={}
    for source in sources:
        options=[g for g in grants if g["source"]==source]
        matched=[g for g in options if (g["purpose"],g["audience"],g["channel"])==
                 (purpose,audience,channel)]
        if not options:
            evidence[source]="UNPROVEN_GRANT"
        elif not matched:
            evidence[source]="SCOPE_DENIED"
        elif len(matched)!=1:
            evidence[source]="AMBIGUOUS_GRANT"
        else:
            g=matched[0]
            if not g["start"]<=day<g["end"]:
                evidence[source]="OUTSIDE_TERM"
            elif g["withdrawn"] is not None and day>=g["withdrawn"]:
                evidence[source]="WITHDRAWN"
            else:
                evidence[source]="PAPER_ALLOWED"
    return dict(state="PAPER_ALLOWED" if all(v=="PAPER_ALLOWED" for v in evidence.values())
                else "PAPER_BLOCKED", sources=evidence)


def render():
    dots=" ".join(f"{20+25*t},{60-8*y}" for t,y in CUE)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 90">\n'
        '  <title>BF098 self-made abstract cue plot</title>\n'
        '  <rect width="220" height="90" fill="#f2f2ed"/>\n'
        '  <path d="M20 15 V60 H185" fill="none" stroke="#303237"/>\n'
        f'  <polyline points="{dots}" fill="none" stroke="#315d90" stroke-width="3"/>\n'
        '</svg>\n'
    )


def report():
    def svg(day,**kw):
        x=dict(asset="abstract-svg",purpose="lesson-replay",audience="local-learner",
               channel="svg",day=day)
        return request(**dict(x,**kw))

    def film(day,**kw):
        x=dict(asset="specimen-cut",purpose="internal-review",audience="lab-only",
               channel="video",day=day)
        return request(**dict(x,**kw))

    cases={
      "selfmade":svg(4),
      "selfmade_expired":svg(30),
      "selfmade_wrong_audience":svg(4,audience="public"),
      "selfmade_missing_geometry_grant":svg(4,grants=(A,F,G)),
      "selfmade_conflicting_geometry":svg(4,grants=(A,B,B,F,G)),
      "fiction_eve":film(6),
      "fiction_withdrawal_boundary":film(7),
      "fiction_expiry_boundary":film(10),
      "fiction_wrong_use":film(5,purpose="train"),
      "fiction_wrong_channel":film(5,channel="audio"),
      "fiction_unknown_time":film(None),
      "mixed_denied_withdrawn":film(7,asset="mixed-cut"),
      "missing_parent":film(4,asset="lost-origin"),
      "cycle":film(4,asset="cycle-a"),
    }
    body=render()
    return dict(version="BF098-paper-v1", cases=cases, cues=CUE,
                abstract_sha256=sha256(body.encode()).hexdigest()), body


if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--new-dir",type=Path,required=True)
    dest=a.parse_args().new_dir
    r, body=report()
    if r["cases"]["selfmade"]["state"]!="PAPER_ALLOWED":
        raise SystemExit("self-made cue denied")
    dest.mkdir()
    (dest/"report.json").write_text(json.dumps(r,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    (dest/"abstract-cues.svg").write_text(body,encoding="utf-8")
