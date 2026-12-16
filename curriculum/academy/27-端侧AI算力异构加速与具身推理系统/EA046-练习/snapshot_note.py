from dataclasses import dataclass
from itertools import product
from typing import Optional


@dataclass(frozen=True)
class Paper:
    issue: str
    edition: int
    text_edition: int
    art_edition: int
    title: Optional[str]
    icon: Optional[str]


def verdict(current, copy):
    if (current.issue,current.edition)!=(copy.issue,copy.edition):
        return "old sheet"
    if (copy.text_edition,copy.art_edition)!=(copy.edition,copy.edition):
        return "mixed draft"
    if copy.title is None or copy.icon is None:
        return "missing note"
    if copy.title!=copy.icon:
        return "review difference"
    return "label consistent"


def independent(cur, copy):
    checks = [(cur.issue==copy.issue and cur.edition==copy.edition,"old sheet"),
              (all(x==copy.edition for x in [copy.text_edition,copy.art_edition]),"mixed draft"),
              (None not in [copy.title,copy.icon],"missing note"),
              (len({copy.title,copy.icon})==1,"review difference")]
    return next((name for ok,name in checks if not ok),"label consistent")


def need(ok, label):
    if not ok:
        raise ValueError(label)


def main():
    active=Paper("II",2,2,2,"leaf","leaf")
    cards={
        "complete": (active,"label consistent"),
        "reused_number": (Paper("I",2,2,2,"leaf","leaf"),"old sheet"),
        "old_edition": (Paper("II",1,1,1,"leaf","leaf"),"old sheet"),
        "torn": (Paper("II",2,1,2,"leaf","leaf"),"mixed draft"),
        "absent": (Paper("II",2,2,2,None,"leaf"),"missing note"),
        "different": (Paper("II",2,2,2,"ring","leaf"),"review difference"),
        "blank_is_value": (Paper("II",2,2,2,"blank","blank"),"label consistent"),
    }
    for label,(copy, expected) in cards.items():
        out=verdict(active,copy)
        need(out==expected==independent(active,copy),"hand row")
        print(label,out)
    count=0
    for values in product(("I","II"),(1,2),(1,2),(1,2),(None,"leaf","ring","blank"),(None,"leaf","ring","blank")):
        a=Paper(*values)
        need(verdict(active,a)==independent(active,a),"independent table")
        count+=1
    hidden=Paper("I",1,2,2,None,"leaf")
    need(verdict(active,hidden)=="old sheet","precedence")
    need(verdict(active,Paper("II",2,2,1,None,None))=="mixed draft","assembly precedence")
    need(verdict(active,Paper("II",2,2,2,None,None))=="missing note","missing both")
    print(f"{count} paper snapshots; 7 hand rows; 3 controls")


if __name__=="__main__":
    main()
