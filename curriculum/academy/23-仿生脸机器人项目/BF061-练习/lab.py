"""Graph contraction over fictitious parts only; no CAD or device inputs."""
from pathlib import Path
from itertools import combinations
import copy,json,sys

def seed():
    return dict(origins={"G":[0,0],"COVER":[1,1],"A":[2,0],"A2":[3,0],
                         "B":[4,2],"C":[6,0],"D":[0,3]},
        fixed=[["G","COVER",[1,1]],["A","A2",[1,0]]],
        joints={
          "ga":["G","A","hinge",[2,0],[0,0]],
          "ab":["A2","B","hinge",[1,2],[0,0]],
          "bc":["B","C","hinge",[2,-2],[0,0]],
          "cg":["C","COVER","hinge",[0,0],[5,-1]],
          "gd":["G","D","slider",[0,3],[0,0]],
        },
        root="G", cut=["cg"], meshes={"G":[2,5],"A":[4],"A2":[6,7,8],"B":[],"C":[9],"D":[10]},
        transmission={"source":"fictional-drive-tag","joint":"ga","sign":-1,"ratio":[1,2]})

def cases():
    src=seed()
    out={"baseline":src}
    for k in ("remesh","other_cut","lost_cut","duplicate_cut","cut_wrong_anchor",
              "fixed_wrong_offset","hidden_hinge","wrong_drive","no_slider","no_root"):
        r=copy.deepcopy(src)
        if k=="remesh":r["meshes"]={"G":[],"C":[11,12,13,14,15,16]}
        if k=="other_cut":r["cut"]=["ab"]
        if k=="lost_cut":r["cut"]=[]
        if k=="duplicate_cut":r["cut"]=["cg","cg"]
        if k=="cut_wrong_anchor":r["joints"]["cg"][-1]=[4,-1]
        if k=="fixed_wrong_offset":r["fixed"][1][-1]=[0,0]
        if k=="hidden_hinge":r["fixed"].append(["G","A",[2,0]])
        if k=="wrong_drive":r["transmission"]["joint"]="mesh-9"
        if k=="no_slider":del r["joints"]["gd"]
        if k=="no_root":r["root"]="external"
        out[k]=r
    return out

def vec(a,b,minus=False):return [x+(-y if minus else y) for x,y in zip(a,b)]
def evaluate(r):
    def bad(k): return dict(status="reject",reason=k)
    o=r["origins"]
    rep={x:x for x in o}
    for a,b,d in r["fixed"]:
        if vec(o[b],o[a],True)!=d: return bad("fixed-reference")
        x,y=rep[a],rep[b]
        s=min(x,y)
        for t in rep:
            if rep[t] in (x,y): rep[t]=s
    if r["root"] not in rep: return bad("root")
    groups={s:sorted(t for t in rep if rep[t]==s) for s in sorted(set(rep.values()))}
    cut=r["cut"];j=r["joints"]
    if len(cut)!=len(set(cut)) or not set(cut)<=j.keys():return bad("cut-identity")
    edges={}
    for n,(a,b,k,aa,bb) in j.items():
        x,y=rep[a],rep[b]
        if x==y:return bad("collapsed-joint")
        w,v=vec(o[a],aa),vec(o[b],bb)
        if w!=v:return bad("anchor-reference")
        edges[n]=[x,y,k,vec(w,o[x],True),vec(v,o[y],True)]
    src=r["transmission"]
    if src["joint"] not in edges or src["sign"] not in (-1,1):return bad("transmission")
    adj={x:[] for x in groups}
    for n,(a,b,*_) in edges.items():
        if n not in cut:
            adj[a].append((b,n)); adj[b].append((a,n))
    root=rep[r["root"]]; parent={root:None}; queue=[root]
    for x in queue:
        for y,n in sorted(adj[x]):
            if parent[x] is not None and parent[x][1]==n:continue
            if y in parent:return bad("tree-cycle")
            parent[y]=[x,n];queue.append(y)
    if set(parent)!=set(groups):return bad("tree-disconnected")
    return dict(status="ready",groups=groups,root=root,
                local_parts={t:vec(o[t],o[s],True) for t,s in rep.items()},
                parent=parent,edges=edges,cut=cut,transmission=src)

def main():
    t=cases()
    out=json.dumps(dict(raw=t,result={k:evaluate(v) for k,v in t.items()}),sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1: print(out,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(out,encoding="utf8")
    else: raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__": main()
