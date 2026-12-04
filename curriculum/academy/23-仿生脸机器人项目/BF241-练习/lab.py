from argparse import ArgumentParser
from dataclasses import dataclass, replace
from fractions import Fraction as F
from pathlib import Path
import csv
import sys

@dataclass(frozen=True)
class Record:
    name: str
    frame: tuple
    command: int | None
    scope: str = "offline-synthetic-v1"
    source: str = "robot-self-toy"
    aligned: bool = True


BANK=(Record("r0",(0,0),10),Record("r1",(2,0),30),Record("r2",(0,2),50))
TARGET=(F(7,4),F(0))
EDGES=(
    ("Action log", "Self pairs", "known command"),
    ("Own observations", "Self pairs", "matched frame"),
    ("Self pairs", "Visual representation", "reconstruct observation"),
    ("Self pairs", "Action model", "recorded command target"),
    ("Self pairs", "Derived command hint", "source of retrieved command"),
    ("External prior (read only)", "Synthetic visual target", "borrowed prior"),
    ("Toy audio input", "Synthetic visual target", "context"),
    ("Synthetic visual target", "Match", "query feature"),
    ("Visual representation", "Match", "reference features"),
    ("Match", "Derived command hint", "paired record lookup"),
    ("Visual representation", "Action model", "visual features"),
    ("Derived command hint", "Use audit", "not a measured label"),
    ("Action model", "Use audit", "prediction"),
    ("Review only", "Use audit", "not a training target"),
)


def match(bank,query,scope="offline-synthetic-v1",source="generator-toy"):
    if source!="generator-toy": return "wrong-query-source",None,None,None
    if scope!="offline-synthetic-v1": return "wrong-scope",None,None,None
    if not bank: return "no-robot-reference",None,None,None
    if any(r.scope!=scope or r.source!="robot-self-toy" for r in bank):
        return "wrong-reference-source",None,None,None
    if len({r.name for r in bank})!=len(bank):
        return "duplicate-reference",None,None,None
    if any(not r.aligned or r.command is None for r in bank):
        return "pair-incomplete",None,None,None
    scores=sorted((sum((a-b)**2 for a,b in zip(query,r.frame)),r.name,r.command) for r in bank)
    dist,name,cmd=scores[0]
    if dist>F(1,4): return "unknown-coverage",None,None,dist
    if len(scores)>1 and scores[1][0]==dist: return "ambiguous",None,None,dist
    return "derived-hint",name,cmd,dist


def label_audit(edge):
    return ("supported" if edge==("robot-self-toy","action-target")
            else "supported" if edge==("generator-toy","visual-target")
            else "separate-upstream" if edge==("external-prior","generator-dependency")
            else "evaluation-only" if edge==("evaluation","assessment")
            else "blocked")


def graph():
    xy={
        "Action log":(95,46),"Own observations":(95,122),"Self pairs":(270,82),
        "Visual representation":(452,39),"Action model":(650,91),
        "External prior (read only)":(95,244),"Toy audio input":(95,326),
        "Synthetic visual target":(270,280),"Match":(452,216),
        "Derived command hint":(650,214),"Review only":(452,355),"Use audit":(834,250),
    }
    results=['<svg xmlns="http://www.w3.org/2000/svg" width="930" height="430" viewBox="0 0 930 430">',
             '<rect width="930" height="430" fill="white"/>',
             '<defs><marker id="a" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L7 3L0 6Z" fill="#596878"/></marker></defs>']
    for a,b,_ in EDGES:
        x,y=xy[a]; u,v=xy[b]
        results.append(f'<line x1="{x+83}" y1="{y}" x2="{u-84}" y2="{v}" stroke="#596878" marker-end="url(#a)"/>')
    for name,(x,y) in xy.items():
        results.append(f'<rect x="{x-83}" y="{y-19}" width="166" height="38" rx="7" fill="#f3f7fb" stroke="#155d9b"/>')
        results.append(f'<text x="{x}" y="{y+4}" text-anchor="middle" font-size="12">{name}</text>')
    return "\n".join(results+['<text x="28" y="407">Teaching lineage: scopes and edge labels in edges.csv. No model trained or executed.</text>',"</svg>",""])


def main():
    p=ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    d=p.parse_args().new_dir
    variants=(
        ("valid",BANK,TARGET,{},("derived-hint","r1",30,F(1,16))),
        ("different-row-order",BANK[::-1],TARGET,{},("derived-hint","r1",30,F(1,16))),
        ("outside-support",BANK,(8,8),{},("unknown-coverage",None,None,100)),
        ("equal-neighbors",BANK+(Record("r3",(2,0),70),),TARGET,{},("ambiguous",None,None,F(1,16))),
        ("no-effective-pair",tuple(replace(r,command=None) if r.name=="r1" else r for r in BANK),
         TARGET,{},("pair-incomplete",None,None,None)),
        ("mismatched-time",tuple(replace(r,aligned=False) if r.name=="r1" else r for r in BANK),
         TARGET,{},("pair-incomplete",None,None,None)),
        ("substitute-human-metadata",tuple(replace(r,source="human-upstream-metadata") if r.name=="r1" else r for r in BANK),
         TARGET,{},("wrong-reference-source",None,None,None)),
        ("wrong-query-source",BANK,TARGET,{"source":"evaluation"},("wrong-query-source",None,None,None)),
        ("missing-bank",(),TARGET,{},("no-robot-reference",None,None,None)),
        ("wrong-scope",BANK,TARGET,{"scope":"unapproved-real-world"},("wrong-scope",None,None,None)),
        ("duplicate-id",BANK+(BANK[-1],),TARGET,{},("duplicate-reference",None,None,None)),
    )
    checks=[]
    for name,bank,q,meta,expected in variants:
        result=match(bank,q,**meta)
        if result!=expected:
            raise RuntimeError((name,result,expected))
        checks.append((name,*("unknown" if x is None else x for x in result)))
    audit=[
        ("robot-self-toy","action-target","supported"),
        ("generator-toy","visual-target","supported"),
        ("external-prior","generator-dependency","separate-upstream"),
        ("evaluation","assessment","evaluation-only"),
        ("human-upstream-metadata","action-target","blocked"),
        ("generator-toy","action-target","blocked"),
        ("evaluation","action-target","blocked"),
    ]
    if any(label_audit((a,b))!=test for a,b,test in audit):
        raise RuntimeError("role mismatch")
    head=("scenario","outcome","record","derived_command","nearest_squared_distance")
    if d is not None:
        d.mkdir()
        for name,h,rows in (
            ("checks.csv",head,checks),
            ("robot-pairs.csv",("record","feature_a","feature_b","logged_command"),
             [(r.name,*r.frame,r.command) for r in BANK]),
            ("roles.csv",("origin","role","outcome"),audit),
            ("edges.csv",("from","to","data_or_role"),EDGES),
        ):
            with (d/name).open("x",encoding="utf-8",newline="") as f:
                csv.writer(f,lineterminator="\n").writerows([h,*rows])
        with (d/"supervision.svg").open("x",encoding="utf-8") as f:
            f.write(graph())
    csv.writer(sys.stdout,lineterminator="\n").writerows([head,*checks])


if __name__=="__main__":
    main()
