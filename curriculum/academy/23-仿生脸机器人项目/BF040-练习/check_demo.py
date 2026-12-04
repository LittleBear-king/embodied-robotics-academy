"""Independent answer key; no generator imports or side effects."""
import csv,sys
from pathlib import Path

KEY={
 "ready":("paper-1 reviewed rev-A chalk-L;chalk-R current;current 1;-1","paper-ready"),
 "untested":("paper-1 reviewed rev-A chalk-L;chalk-R current;untested 1;","direction-unverified"),
 "signed-untested":("paper-1 reviewed rev-A chalk-L;chalk-R current;untested 1;-1","direction-unverified"),
 "old-witness":("paper-1 reviewed rev-A chalk-L;chalk-R current;old 1;-1","direction-unverified"),
 "unsigned":("paper-1 pending rev-A chalk-L;chalk-R current;current 1;-1","review-pending"),
 "empty-pointer":("_ reviewed rev-A chalk-L;chalk-R current;current 1;-1","rollback-unqualified"),
 "same-package":("paper-2 reviewed rev-A chalk-L;chalk-R current;current 1;-1","rollback-unqualified"),
 "wrong-rollback":("paper-old reviewed rev-A chalk-L;chalk-R current;current 1;-1","rollback-unqualified"),
 "draft-rollback":("paper-draft reviewed rev-A chalk-L;chalk-R current;current 1;-1","rollback-unqualified"),
 "odd-scope":("paper-1 reviewed rev-B chalk-L;chalk-R current;current 1;-1","scope-or-roster"),
 "duplicate-axis":("paper-1 reviewed rev-A chalk-L;chalk-L current;current 1;-1","scope-or-roster"),
 "wrong-sign":("paper-1 reviewed rev-A chalk-L;chalk-R current;current 1;0","direction-unverified"),
}
def require(ok,label):
    if not ok: raise ValueError(label)
def check(d):
    def rd(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    archive=rd("archive")
    require(len(archive)==3 and {(r["name"],r["scope"],r["status"]) for r in archive}==
            {("paper-1","rev-A","accepted"),("paper-old","rev-B","accepted"),("paper-draft","rev-A","pending")},"archive")
    source,decisions=rd("package"),rd("decision")
    for table in (source,decisions):
        require(len(table)==12 and {r["case"] for r in table}==set(KEY),"roster")
    for r in source:
        actual=" ".join(r[k] or "_" for k in ("proposed_previous","signoff","scope","axes","direction_evidence","signs"))
        require(r["package"]=="paper-2" and actual==KEY[r["case"]][0],"package evidence")
    for r in decisions:
        require(r["effects"]=="0","no actions")
        card,gate=KEY[r["case"]]
        previous,signoff,*_=card.split()
        previous="" if previous=="_" else previous
        require((r["signoff"],r["proposed_previous"],r["gate"])==(signoff,previous,gate),"decision")
        require((r["eligible_pointer"],r["eligible_signs"])==
                (("paper-1","1;-1") if r["case"]=="ready" else ("","")),"release fields")
    return len(decisions)
if __name__=="__main__":
    print("Verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "fictional delivery decisions and zero actions.")
