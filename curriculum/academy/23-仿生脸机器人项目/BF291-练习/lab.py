"""External paper benchmark fixture, deterministic and local."""
import argparse,csv
from pathlib import Path

# case, planar transform, synthetic light gain, input target tuple
PLAN=(("front_bright",0,2,1,2),("front_dim",0,1,1,2),
      ("turn_bright",1,2,1,2),("turn_dim",1,1,1,2),
      ("mirror_probe",1,1,-1,3),("zero_probe",0,2,0,0))

def render(vals):
 name,pose,light,x,y=vals
 u,v=(x,y) if pose==0 else (-y,x)
 return (name,"paper-v1",u,v,light*(1+x*x+y*y))

def grader(out):
    lookup={r[0]:r[1:] for r in [
      ("front_bright","paper-v1",1,2,12),("front_dim","paper-v1",1,2,6),
      ("turn_bright","paper-v1",-2,1,12),("turn_dim","paper-v1",-2,1,6),
      ("mirror_probe","paper-v1",-3,-1,11),("zero_probe","paper-v1",0,0,2)]}
    seen=set()
    for row in out:
        key,version,u,v,q=row
        if key not in lookup or key in seen: return "bad_identity"
        seen.add(key)
        expected=lookup[key]
        if version!=expected[0]: return "version_mismatch"
        if any(type(e) is not int for e in (u,v,q)): return "type_mismatch"
        if (u,v)!=expected[1:3]: return "geometry_mismatch"
        if q!=expected[3]: return "lighting_mismatch"
    return "accepted" if seen==lookup.keys() else "coverage_missing"
HEADER=("case","version","u","v","intensity")
def check_csv(path):
    try:
        with path.open(encoding="utf-8",newline="") as f:
            records=csv.reader(f)
            if tuple(next(records,()))!=HEADER:
                return "header_mismatch"
            out=[]
            for r in records:
                if len(r)!=5:
                    return "shape_mismatch"
                try:
                    values=tuple(int(v) for v in r[2:])
                except ValueError:
                    return "type_mismatch"
                if tuple(map(str,values))!=tuple(r[2:]):
                    return "type_mismatch"
                out.append((*r[:2],*values))
    except (OSError,UnicodeError,csv.Error):
        return "unreadable"
    return grader(out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    flags=p.add_mutually_exclusive_group()
    flags.add_argument("--new-dir",type=Path)
    flags.add_argument("--check",type=Path)
    args=p.parse_args(); out=args.new_dir
    if args.check:
        result=check_csv(args.check)
        print(result)
        raise SystemExit(0 if result=="accepted" else 2)
    rows=tuple(map(render,PLAN))
    a=rows[0]
    probes=(("full",rows,"accepted"),("reversed",rows[::-1],"accepted"),
       ("missing",rows[:-1],"coverage_missing"),("duplicate",rows+(a,),"bad_identity"),
       ("wrong_version",((a[0],"paper-v0",*a[2:]),)+rows[1:],"version_mismatch"),
       ("wrong_pose",rows[:2]+((rows[2][0],"paper-v1",1,2,12),)+rows[3:],"geometry_mismatch"),
       ("mirror",rows[:4]+((rows[4][0],"paper-v1",3,-1,11),)+rows[5:],"geometry_mismatch"),
       ("wrong_light",(a[:4]+(6,),)+rows[1:],"lighting_mismatch"),
       ("wrong_type",(a[:2]+(True,)+a[3:],)+rows[1:],"type_mismatch"),
       ("wrong_id",(("front_extra",*a[1:]),)+rows[1:],"bad_identity"))
    ds=[]
    for name,rows2,expected in probes:
        status=grader(rows2)
        if status!=expected: raise RuntimeError(name)
        ds.append((name,status))
    if out:
        out.mkdir()
        for name,h,data in (
          ("inputs.csv","case,pose,light,x,y",PLAN),
          ("reference.csv","case,version,u,v,intensity",rows),
          ("probes.csv","probe,status",ds),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
    print(f"{len(rows)} paper poses; {len(ds)} output-contract checks")
if __name__=="__main__": main()
