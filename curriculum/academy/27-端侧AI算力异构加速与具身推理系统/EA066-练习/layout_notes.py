from dataclasses import dataclass
from itertools import product
from typing import Optional


@dataclass(frozen=True)
class Forecast:
    sheet: str
    issue: int
    color: str
    confidence: int


@dataclass(frozen=True)
class ReviewSlip:
    sheet: str
    issue: int
    color: str
    source: str


PAPER=Forecast("board",2,"blue",9)
ROWS=(
    ("forecast_only",None,"no review slip"),
    ("same_color",ReviewSlip("board",2,"blue","editor"),"specified match"),
    ("different_color",ReviewSlip("board",2,"ochre","editor"),"specified difference"),
    ("wrong_issue",ReviewSlip("board",1,"blue","editor"),"identity mismatch"),
    ("wrong_sheet",ReviewSlip("other",2,"blue","editor"),"identity mismatch"),
    ("source_echo",ReviewSlip("board",2,"blue","forecast"),"not separate source"),
)


def need(test, label):
    if not test:
        raise ValueError(label)


def crosscheck(a: Forecast, b: Optional[ReviewSlip]):
    need(type(a) is Forecast,"forecast slot")
    if b is None:
        return "no review slip"
    need(type(b) is ReviewSlip,"review slot")
    if b.source!="editor":
        return "not separate source"
    if (a.sheet,a.issue)!=(b.sheet,b.issue):
        return "identity mismatch"
    if a.color!=b.color:
        return "specified difference"
    return "specified match"


def matrix(a,b):
    if b is None:
        return "no review slip"
    i=a.sheet==b.sheet and a.issue==b.issue
    c=a.color==b.color
    s=b.source=="editor"
    table={(True,True):"specified match",(True,False):"specified difference",
           (False,True):"identity mismatch",(False,False):"identity mismatch"}
    return table[i,c] if s else "not separate source"


def main():
    for name,row,want in ROWS:
        result=crosscheck(PAPER,row)
        need(result==want==matrix(PAPER,row),"hand row")
        print(name,result)
    n=0
    for sheet,issue,color,source,score in product(("board","other"),(1,2),
            ("blue","ochre","blank"),("editor","forecast"),range(5)):
        a=Forecast("board",2,"blue",score)
        b=ReviewSlip(sheet,issue,color,source)
        need(crosscheck(a,b)==matrix(a,b),"matrix")
        need(crosscheck(a,None)=="no review slip","confidence irrelevant")
        n+=1
    for x,y,label in ((ROWS[1][1],None,"forecast slot"),(PAPER,PAPER,"review slot")):
        try:
            crosscheck(x,y)
        except ValueError as exc:
            need(str(exc)==label,"wrong reason")
        else:
            raise ValueError("wrong record type accepted")
    need(crosscheck(Forecast("board",2,"blue",10**6),None)=="no review slip","score not a slip")
    print(f"{n} paper comparisons; 6 hand rows; 3 controls")


if __name__=="__main__":
    main()
