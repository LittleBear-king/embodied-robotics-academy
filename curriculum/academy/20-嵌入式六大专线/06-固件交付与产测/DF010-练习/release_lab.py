"""In-memory contract checks over invented release evidence, never releases anything."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Evidence:
    author:str
    role:str
    subject:str
    artifact:str
    kind:str
    valid:bool=True
EXPECTED={"scope":"engineering","verification":"test","approval":"quality"}
def review(rows, subject, artifact):
    matches={}
    for kind,role in EXPECTED.items():
        eligible=[r for r in rows if r.subject==subject and r.artifact==artifact and r.kind==kind]
        if len(eligible)!=1:
            return ("MISSING" if not eligible else "AMBIGUOUS",kind)
        r=eligible[0]
        if not r.valid: return "INVALID",kind
        if r.role!=role: return "WRONG_ROLE",kind
        matches[kind]=r.author
    if matches["verification"]==matches["approval"]:
        return "CONFLICT_OF_DUTY","approval"
    return "READY_FOR_INDEPENDENT_SIGNOFF",""
if __name__=="__main__":
    from dataclasses import replace
    s,a="duck-alt","artifact-a"
    good=[Evidence("a","engineering",s,a,"scope"),Evidence("b","test",s,a,"verification"),Evidence("c","quality",s,a,"approval")]
    cases=[
      (good,("READY_FOR_INDEPENDENT_SIGNOFF","")),
      (good[:2],("MISSING","approval")),
      (good[:2]+[replace(good[2],artifact="artifact-b")],("MISSING","approval")),
      (good[:2]+[replace(good[2],subject="duck-other")],("MISSING","approval")),
      (good+[good[1]],("AMBIGUOUS","verification")),
      (good[:1]+[replace(good[1],valid=False)]+good[2:],("INVALID","verification")),
      (good[:2]+[replace(good[2],role="test")],("WRONG_ROLE","approval")),
      (good[:2]+[replace(good[2],author="b")],("CONFLICT_OF_DUTY","approval")),
    ]
    for rows,want in cases:
        assert review(rows,s,a)==want
        print(want)
